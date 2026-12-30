"""Read and write PDF content at the level the subnet scores: one text-showing operator at a time.

The walker interprets the operators that place text (q, Q, cm, BT, ET, Tf, TL, Tm, Td, TD, T*, Tj, TJ, ', ")
and the marked-content operators (BMC, BDC, EMC). Every text-showing operator becomes a ``TextOp`` with its
position in user space, its font, its raw string bytes and the marked content that encloses it.
"""

from __future__ import annotations

import io
import math
from dataclasses import dataclass

import pikepdf

from . import limits

IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
SHOW_OPS = {"Tj", "TJ", "'", '"'}


class PdfError(ValueError):
    """A PDF that cannot be read inside the ceilings."""


@dataclass(frozen=True)
class TextOp:
    page: int
    seq: int  # index among the page's text-showing operators, content order
    block: int  # index of the enclosing BT..ET block on the page
    x: float
    y: float
    k: int  # text-showing operators since the last positioning operator
    font: str  # BaseFont name without the slash
    size: float  # effective font size in user space
    text: bytes
    mcid: int | None  # innermost enclosing marked-content id
    artifact: bool  # inside an /Artifact marked-content sequence

    @property
    def key(self) -> tuple[int, float, float, int]:
        return (self.page, round(self.x, 1), round(self.y, 1), self.k)

    @property
    def signature(self) -> tuple:
        return (self.key, self.font, round(self.size, 2), self.text)

    def decoded(self) -> str:
        return decode_bytes(self.text)


def decode_bytes(raw: bytes) -> str:
    return raw.decode("cp1252", errors="replace")


def mul(a: tuple, b: tuple) -> tuple:
    """Matrix product a x b in PDF row-vector convention."""
    return (
        a[0] * b[0] + a[1] * b[2],
        a[0] * b[1] + a[1] * b[3],
        a[2] * b[0] + a[3] * b[2],
        a[2] * b[1] + a[3] * b[3],
        a[4] * b[0] + a[5] * b[2] + b[4],
        a[4] * b[1] + a[5] * b[3] + b[5],
    )


def open_pdf(data: bytes) -> pikepdf.Pdf:
    if not isinstance(data, (bytes, bytearray)) or len(data) == 0:
        raise PdfError("empty pdf")
    if len(data) > limits.MAX_PDF_BYTES:
        raise PdfError("pdf too large")
    if not bytes(data[:1024]).lstrip().startswith(b"%PDF-"):
        raise PdfError("not a pdf")
    try:
        pdf = pikepdf.open(io.BytesIO(bytes(data)))
    except Exception as exc:  # pikepdf raises several types for broken input
        raise PdfError(f"unreadable pdf: {type(exc).__name__}") from None
    try:
        n = len(pdf.pages)
    except Exception:
        raise PdfError("unreadable page tree") from None
    if n == 0 or n > limits.MAX_PAGES:
        raise PdfError("page count out of range")
    return pdf


def _num(x) -> float:
    try:
        v = float(x)
    except Exception:
        raise PdfError("bad number operand") from None
    if not math.isfinite(v):
        raise PdfError("non-finite number")
    return v


def _font_name(resources, name) -> str:
    try:
        fonts = resources.get("/Font")
        f = fonts.get(name) if fonts is not None else None
        if f is not None and "/BaseFont" in f:
            return str(f.BaseFont).lstrip("/")
    except Exception:
        pass
    return str(name).lstrip("/")


def _mcid_of(props, resources) -> int | None:
    try:
        if isinstance(props, pikepdf.Name):
            pr = resources.get("/Properties")
            props = pr.get(props) if pr is not None else None
        if isinstance(props, pikepdf.Dictionary) and "/MCID" in props:
            v = int(props.MCID)
            if 0 <= v < 10_000_000:
                return v
    except Exception:
        return None
    return None


def instructions(page: pikepdf.Page) -> list:
    try:
        ops = pikepdf.parse_content_stream(page)
    except Exception:
        raise PdfError("unreadable content stream") from None
    if len(ops) > limits.MAX_OPS_PER_PAGE:
        raise PdfError("too many operators on a page")
    return ops


def page_text_ops(pdf: pikepdf.Pdf, pno: int, ops: list | None = None) -> list[TextOp]:
    page = pdf.pages[pno]
    try:
        resources = page.resources
    except Exception:
        resources = pikepdf.Dictionary()
    if ops is None:
        ops = instructions(page)
    out: list[TextOp] = []
    ctm = IDENTITY
    font, size, leading = "", 0.0, 0.0
    gstack: list[tuple] = []
    tm = tlm = IDENTITY
    block = -1
    k = 0
    mc: list[tuple[str, int | None]] = []
    for ins in ops:
        if isinstance(ins, pikepdf.ContentStreamInlineImage):
            continue
        op = str(ins.operator)
        a = ins.operands
        if op == "q":
            if len(gstack) < 256:
                gstack.append((ctm, font, size, leading))
        elif op == "Q":
            if gstack:
                ctm, font, size, leading = gstack.pop()
        elif op == "cm" and len(a) == 6:
            ctm = mul(tuple(_num(v) for v in a), ctm)
        elif op == "BT":
            tm = tlm = IDENTITY
            block += 1
            k = 0
        elif op == "Tf" and len(a) == 2:
            font = _font_name(resources, a[0])
            size = _num(a[1])
        elif op == "TL" and len(a) == 1:
            leading = _num(a[0])
        elif op == "Tm" and len(a) == 6:
            tm = tlm = tuple(_num(v) for v in a)
            k = 0
        elif op in ("Td", "TD") and len(a) == 2:
            tx, ty = _num(a[0]), _num(a[1])
            if op == "TD":
                leading = -ty
            tm = tlm = mul((1.0, 0.0, 0.0, 1.0, tx, ty), tlm)
            k = 0
        elif op == "T*":
            tm = tlm = mul((1.0, 0.0, 0.0, 1.0, 0.0, -leading), tlm)
            k = 0
        elif op in SHOW_OPS:
            if op in ("'", '"'):
                tm = tlm = mul((1.0, 0.0, 0.0, 1.0, 0.0, -leading), tlm)
                k = 0
            raw = b""
            try:
                arg = a[-1] if a else None
                if isinstance(arg, pikepdf.String):
                    raw = bytes(arg)
                elif isinstance(arg, pikepdf.Array):
                    raw = b"".join(bytes(e) for e in arg if isinstance(e, pikepdf.String))
            except Exception:
                raw = b""
            trm = mul(tm, ctm)
            eff = abs(size) * math.hypot(trm[2], trm[3])
            mcid = None
            for _, m in reversed(mc):
                if m is not None:
                    mcid = m
                    break
            art = any(t == "/Artifact" for t, _ in mc)
            out.append(TextOp(pno, len(out), max(block, 0), trm[4], trm[5], k, font, eff, raw, mcid, art))
            k += 1
            if len(out) > limits.MAX_TEXT_OPS:
                raise PdfError("too many text operators")
        elif op == "BDC" and len(a) >= 1:
            if len(mc) < 64:
                mc.append((str(a[0]), _mcid_of(a[1] if len(a) > 1 else None, resources)))
        elif op == "BMC" and len(a) >= 1:
            if len(mc) < 64:
                mc.append((str(a[0]), None))
        elif op == "EMC":
            if mc:
                mc.pop()
    return out


def doc_text_ops(pdf: pikepdf.Pdf) -> list[list[TextOp]]:
    pages = []
    total = 0
    for i in range(len(pdf.pages)):
        ops = page_text_ops(pdf, i)
        total += len(ops)
        if total > limits.MAX_TEXT_OPS:
            raise PdfError("too many text operators")
        pages.append(ops)
    return pages


# ---------------------------------------------------------------- writing

def pdf_string(text: str) -> bytes:
    raw = text.encode("cp1252", errors="replace")
    out = bytearray(b"(")
    for ch in raw:
        if ch in (0x28, 0x29, 0x5C):
            out += b"\\" + bytes([ch])
        elif ch < 0x20 or ch > 0x7E:
            out += b"\\%03o" % ch
        else:
            out.append(ch)
    out += b")"
    return bytes(out)


def fmt(v: float) -> str:
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return s if s not in ("", "-0") else "0"


STD_FONTS = ("Helvetica", "Helvetica-Bold", "Helvetica-Oblique", "Times-Roman", "Times-Bold", "Times-Italic")


def build_pdf(page_streams: list[bytes], fonts: dict[str, str], title: str | None = None,
              size: tuple[float, float] = (612.0, 792.0)) -> bytes:
    """Write an untagged PDF: standard Type 1 fonts, one content stream per page."""
    pdf = pikepdf.new()
    font_objs = {}
    for res_name, base in fonts.items():
        font_objs[res_name] = pdf.make_indirect(pikepdf.Dictionary(
            Type=pikepdf.Name.Font, Subtype=pikepdf.Name.Type1,
            BaseFont=pikepdf.Name("/" + base), Encoding=pikepdf.Name.WinAnsiEncoding))
    resources = pikepdf.Dictionary(Font=pikepdf.Dictionary({"/" + k: v for k, v in font_objs.items()}))
    for stream in page_streams:
        page = pikepdf.Dictionary(
            Type=pikepdf.Name.Page,
            MediaBox=pikepdf.Array([0, 0, size[0], size[1]]),
            Resources=resources,
            Contents=pdf.make_stream(stream),
        )
        pdf.pages.append(pikepdf.Page(page))
    if title:
        pdf.docinfo["/Title"] = title
    buf = io.BytesIO()
    pdf.save(buf, deterministic_id=True, compress_streams=True)
    return buf.getvalue()


def normalise_upload(data: bytes) -> bytes:
    """Re-save a customer file the way the generator saves tasks: same metadata shape, no producer."""
    pdf = open_pdf(data)
    title = None
    try:
        if "/Title" in pdf.docinfo:
            title = str(pdf.docinfo["/Title"])[:300]
    except Exception:
        title = None
    try:
        for k in list(pdf.docinfo.keys()):
            del pdf.docinfo[k]
        if title:
            pdf.docinfo["/Title"] = title
        if "/Metadata" in pdf.Root:
            del pdf.Root["/Metadata"]
    except Exception:
        pass
    buf = io.BytesIO()
    pdf.save(buf, deterministic_id=True, compress_streams=True)
    return buf.getvalue()
