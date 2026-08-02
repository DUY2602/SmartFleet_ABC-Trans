# CSS

`tailwind.src.css` defines the shared theme and scans all Jinja templates. `tailwind.css` is the
generated artifact used at runtime and must be rebuilt after template class changes:

```bash
npm ci
npm run css:build
```

The layouts use mobile-first grids, horizontally scrollable tables, visible focus states, readable
status labels, and reduced-motion handling across A1&ndash;A4.
