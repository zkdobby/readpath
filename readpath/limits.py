"""Ceilings on everything a stranger can send. One place, named constants."""

MAX_PDF_BYTES = 8 * 1024 * 1024          # largest PDF a miner may return or a customer may upload
MAX_B64_CHARS = (MAX_PDF_BYTES * 4) // 3 + 16
MAX_PAGES = 40                           # pages per document
MAX_OPS_PER_PAGE = 200_000               # content stream operators per page
MAX_TEXT_OPS = 50_000                    # text-showing operators per document
MAX_STRUCT_ELEMS = 20_000                # structure elements walked per document
MAX_STRUCT_DEPTH = 64                    # nesting depth of the structure tree
MAX_ROLEMAP_HOPS = 8                     # role map chain length
MAX_ALT_CHARS = 2_000                    # alt text read per figure
MAX_LANG_CHARS = 35                      # BCP 47 tag length
RENDER_DPI = 36                          # gate render resolution
RENDER_MAX_PAGES = 12                    # pages rendered by the visual gate
RENDER_TOLERANCE = 0.002                 # fraction of pixels allowed to differ by more than 32 levels
MINER_TIMEOUT_S = 25.0                   # validator waits this long for a miner
SCORE_TIMEOUT_S = 30.0                   # one scoring run in its sandbox
SCORE_MEMORY_BYTES = 1536 * 1024 * 1024  # address space cap for the scoring sandbox
MAX_REQUEST_BYTES = MAX_B64_CHARS + 4096 # JSON body ceiling on every HTTP endpoint
