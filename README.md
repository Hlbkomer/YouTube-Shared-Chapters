# Shared YouTube Chapters

Public pre-generated chapters for [Timestamps & Summaries for YT](https://github.com/Hlbkomer/YouTube-Timestamps-and-Summaries). Generate once and share the result across extension users, without a database or application server.

The bot publishes `chapters/<videoId>.json`. GitHub Actions validates the records and GitHub Pages serves them at:

`https://hlbkomer.github.io/YouTube-Shared-Chapters/chapters/<videoId>.json`

Users need no GitHub account or key. Only trusted publishers can change the library. The extension displays the text as **Shared chapters** in its existing sidebar.

See [the format and bot setup](BOT_SETUP.md). The initial record imports 19 timestamps from the owner's existing public bot comment. Its original model, generation time and grounding metadata are unknown and are deliberately omitted.

[Schema](schema.json) · [Example](chapters/9mFfyMWGKiw.json) · [App](https://github.com/Hlbkomer/YouTube-Timestamps-and-Summaries)
