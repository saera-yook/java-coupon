# Quiz Docs Structure

Expected layout in repo root:

```
docs/quiz/
├── README.md         # index table
├── TEMPLATE.md       # CARL template
├── 01/
│   ├── README.md
│   └── images/
└── <NN>/
    ├── README.md
    └── images/
```

Index table format in `docs/quiz/README.md`:

```
| Quiz | Title | Status | Doc |
| --- | --- | --- | --- |
| 01 | ... | done | [docs/quiz/01/README.md](./01/README.md) |
```

The script updates the `Status` column to `done` and fills `Doc` with the link above.
