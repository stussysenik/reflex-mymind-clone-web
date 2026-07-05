## 1. iA Writer design system (tokens + fonts + CSS)

- [x] 1.1 iA-style type via the system **monospace** stack (`ui-monospace`/SF Mono/Menlo…) — the unmistakable iA Writer signature with zero font-download risk; bundling the OFL iA Writer Mono/Quattro is deferred (the `@font-face` slot is the fallback head of the stack)
- [x] 1.2 Rewrite `theme.py`: monochrome ink-on-paper ramp, hairline border tone, type scale; removed warm cream + yellow accent + per-type colours (colour kept only for the graph)
- [x] 1.3 Rewrite `assets/custom.css` for the monochrome system; kept spinner + hover-action rules
- [x] 1.4 App font set via `theme.FONT` (mono) in `reflex_mymind.py` / shell
- [x] 1.5 Verified in browser: board + auth re-skin to iA monochrome, type legible, no colour bleed

## 2. Card restyle + clickability + unknown-type fallback

- [x] 2.1 `atoms.py`: added `website` to known types; `type_label()` falls back to the raw type (uppercased by the card); `type_color()` retired from card chrome
- [x] 2.2 `card.py`: monochrome restyle — monospace uppercase type label, hairline rules, no colour badge
- [x] 2.3 `card.py`: card body is a click target opening the inspector; inline actions + tag pills use `.stop_propagation`
- [x] 2.4 Verified in browser: empty-title/article card renders the `ARTICLE` label + "Article" heading fallback; clicking a card opens the inspector

## 3. Media inspector (state)

- [x] 3.1 `BoardState`: `inspect_id`, `inspect_open`, `zoomed`; `open_inspect`/`close_inspect`/`set_inspect_open`/`toggle_zoom`/`inspect_next`/`inspect_prev`
- [x] 3.2 `inspected` + `inspect_pos` computed vars derived from `self.cards` (live-update with enrichment/edits)
- [x] 3.3 Dedicated `inspect_archive`/`inspect_restore`/`inspect_delete`/`inspect_edit` — close the inspector, then route through the shared `_mutate`/`start_edit` (single coherent state delta)

## 4. Media inspector (component)

- [x] 4.1 `components/inspector.py`: `rx.dialog.root` driven by `inspect_open`, our own monochrome chrome
- [x] 4.2 Full-resolution media: `object-fit: contain` by default; click toggles actual/zoom (verified via computed `maxWidth`/`cursor`)
- [x] 4.3 Metadata column: title (a11y `dialog.title`), content (`dialog.description`), source link, tags, type label, saved timestamp
- [x] 4.4 In-place lifecycle actions + `Esc`/backdrop dismiss (Radix) + `←`/`→` nav (global keydown in `layout._HOTKEY` — `rx.script` nested in the dialog does NOT execute; see memory)
- [x] 4.5 Mounted in `pages/board.py`. NOTE: board-first — search/graph reuse the inspector only for cards present in `BoardState.cards`; wiring search/graph result lists is a small follow-up

## 5. Verification (live, real corpus)

- [ ] 5.1 (USER) Sign in as `itsmxzou@gmail.com` → board renders the real ~3,130-card library in the iA skin (server running on :3010)
- [x] 5.2 Click image card → inspector opens → image zooms (fit↔actual) → `Esc` closes — verified with a seeded image card
- [x] 5.3 `←`/`→` step through cards; archive from the inspector closes it and reflects on the board — verified (fixed a chained-event close bug)
- [~] 5.4 Mixed types render with monospace labels, no crash — verified for `image`/`article`/empty-title; `website` fallback exercised via `type_label` default (real `website` cards appear in the user's corpus)
- [x] 5.5 Gates: `ruff check` + `ruff format` clean; `reflex` compiles & runs; `openspec validate add-media-inspector-and-ia-reskin --strict` passes; browser console clean of app errors
