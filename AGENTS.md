# seer — agent rules

rules: /Users/artyomantoshkin/server/know/entries/rules.md

Project knowledge lives in the seer knowledge base (migrated from harness
files 2026-12-03): call MCP `seer_search` BEFORE work (goals tagged `src:seer`),
distill decisions/fixes via MCP `seer_save` after. Stub pointer: harness/INDEX.md.

seer MCP transport errors (getaddrinfo ENOTFOUND / EAI_AGAIN / timeout) are
transient *.twc1.net DNS flakiness, not the server being down — retry the call
up to 3x before concluding anything; only empty seer_search results mean "not found".
