---
name: quiz-docs-creator
description: Automate quiz documentation setup for the java-coupon project. Use when the user asks to write or record a quiz solution (e.g., "퀴즈를 해결한 과정을 문서로 만들어줘", "퀴즈 문서 만들어줘", "퀴즈 기록 남겨줘") - create docs/quiz/<NN>/ with images/, copy docs/quiz/TEMPLATE.md to README.md, and update docs/quiz/README.md to mark the quiz done with a doc link.
---

# Quiz Docs Creator

## Overview
Create and register a new quiz document in the `docs/quiz` structure, then fill the template with the quiz write-up.

## Workflow
1) Run the creation script to make the folder, copy the template, and update the index.
2) Open the new README and write the quiz content using the template sections.
3) Add images to `images/` and link them where appropriate.

## Script
Use the script to create the quiz folder and update the index:

```bash
python3 .codex/skills/quiz-docs-creator/scripts/create_quiz_doc.py \
  --quiz <NN> \
  --root <repo-root>
```

Notes:
- `<NN>` is the quiz number (e.g., `4` or `04`).
- `<repo-root>` is the project root (e.g., `/Users/saera/woowacourse/level4/java-coupon`).
- The script expects `docs/quiz/TEMPLATE.md` and `docs/quiz/README.md` to exist.

## After Script: Fill the Template
- Replace placeholders in `docs/quiz/<NN>/README.md` using the current quiz context.
- Store screenshots in `docs/quiz/<NN>/images/` and link them in context.
- When writing the content, add short recommendation notes at relevant sections for where logs or images would be helpful.

## References
- `references/structure.md` for expected directory layout and index table format.
