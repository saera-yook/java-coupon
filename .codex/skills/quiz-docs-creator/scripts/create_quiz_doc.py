#!/usr/bin/env python3
import argparse
import os
import shutil
import sys


def parse_args():
    parser = argparse.ArgumentParser(description="Create quiz doc folder, copy template, update index.")
    parser.add_argument("--quiz", required=True, help="Quiz number (e.g., 4 or 04)")
    parser.add_argument(
        "--root",
        default=os.getcwd(),
        help="Repository root (default: current working directory)",
    )
    return parser.parse_args()


def normalize_quiz(quiz_raw):
    quiz = quiz_raw.strip()
    if not quiz.isdigit():
        raise ValueError("Quiz number must be digits (e.g., 4 or 04).")
    return quiz.zfill(2)


def ensure_paths(root):
    quiz_dir = os.path.join(root, "docs", "quiz")
    template_path = os.path.join(quiz_dir, "TEMPLATE.md")
    index_path = os.path.join(quiz_dir, "README.md")
    if not os.path.isdir(quiz_dir):
        raise FileNotFoundError(f"Quiz docs directory not found: {quiz_dir}")
    if not os.path.isfile(template_path):
        raise FileNotFoundError(f"Template not found: {template_path}")
    if not os.path.isfile(index_path):
        raise FileNotFoundError(f"Index not found: {index_path}")
    return quiz_dir, template_path, index_path


def create_quiz_folder(quiz_dir, quiz_num, template_path):
    target_dir = os.path.join(quiz_dir, quiz_num)
    images_dir = os.path.join(target_dir, "images")
    readme_path = os.path.join(target_dir, "README.md")

    if os.path.exists(readme_path):
        raise FileExistsError(f"README already exists: {readme_path}")

    os.makedirs(images_dir, exist_ok=True)
    shutil.copyfile(template_path, readme_path)
    return readme_path


def update_index(index_path, quiz_num):
    with open(index_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    updated = False
    new_lines = []
    for line in lines:
        if line.startswith("|") and f"| {quiz_num} |" in line:
            parts = [p.strip() for p in line.strip().split("|")]
            # parts example: ['', '01', 'Title', 'done', 'docs/quiz/01/README.md', '']
            if len(parts) < 5:
                raise ValueError(f"Unexpected table row format: {line}")
            quiz = parts[1]
            title = parts[2]
            status = "done"
            doc = f"[docs/quiz/{quiz_num}/README.md](./{quiz_num}/README.md)"
            new_line = f"| {quiz} | {title} | {status} | {doc} |\n"
            new_lines.append(new_line)
            updated = True
        else:
            new_lines.append(line)

    if not updated:
        raise ValueError(f"Quiz row not found in index for {quiz_num}.")

    with open(index_path, "w", encoding="utf-8") as f:
        f.writelines(new_lines)


def main():
    args = parse_args()
    try:
        quiz_num = normalize_quiz(args.quiz)
        quiz_dir, template_path, index_path = ensure_paths(args.root)
        readme_path = create_quiz_folder(quiz_dir, quiz_num, template_path)
        update_index(index_path, quiz_num)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    print(f"Created: {readme_path}")
    print(f"Updated index: {index_path}")


if __name__ == "__main__":
    main()
