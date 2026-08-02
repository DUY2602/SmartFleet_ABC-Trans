# Static assets

Flask serves the built Tailwind stylesheet, the order-form progressive enhancement script, and the
favicon from this directory.

| Path | Responsibility |
|---|---|
| `css/tailwind.src.css` | Tailwind source, theme tokens, and template source discovery |
| `css/tailwind.css` | Built stylesheet included in the source package |
| `js/order_form.js` | Optional location suggestions, field help, and duplicate-submit prevention |
| `img/favicon.svg` | Application favicon |

All business operations remain server-side. JavaScript does not call FastAPI or Supabase directly.
