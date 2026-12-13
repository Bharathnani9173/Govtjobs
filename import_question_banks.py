
import os
import json

import django

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "config.settings"
)

django.setup()

from jobportal.models import Exam, QuizQuestion


QUESTION_BANK_DIR = os.path.join(
    "jobportal",
    "question_banks"
)


def get_questions(data):

    if isinstance(data, dict):

        return (
            data.get("exam"),
            data.get("questions", [])
        )

    if isinstance(data, list):

        if not data:
            return None, []

        exam_name = None

        if isinstance(data[0], dict):
            exam_name = data[0].get("exam_name")

        return exam_name, data

    return None, []


def get_value(item, *names, default=""):

    for name in names:

        value = item.get(name)

        if value is not None:
            return str(value).strip()

    return default


def main():

    total_added = 0
    total_updated = 0
    total_skipped = 0
    total_errors = 0

    for filename in sorted(os.listdir(QUESTION_BANK_DIR)):

        if not filename.endswith(".json"):
            continue

        if "backup" in filename.lower():
            continue

        filepath = os.path.join(
            QUESTION_BANK_DIR,
            filename
        )

        print()
        print("=" * 70)
        print("FILE:", filename)

        try:

            with open(
                filepath,
                "r",
                encoding="utf-8-sig"
            ) as f:

                data = json.load(f)

        except Exception as e:

            print("ERROR READING JSON:", e)
            total_errors += 1
            continue

        exam_name, questions = get_questions(data)

        if not exam_name:

            print("SKIPPED: Exam name not found")
            total_errors += 1
            continue

        exam = Exam.objects.filter(
            name__iexact=exam_name.strip()
        ).first()

        if not exam:

            print("SKIPPED: Exam not found:", exam_name)
            total_errors += 1
            continue

        print("EXAM:", exam.name)
        print("JSON QUESTIONS:", len(questions))

        added = 0
        updated = 0
        skipped = 0

        for item in questions:

            if not isinstance(item, dict):
                skipped += 1
                continue

            # -----------------------------------------
            # ENGLISH QUESTION
            # -----------------------------------------

            question_text = get_value(
                item,
                "question",
                "Question"
            )

            if not question_text:
                skipped += 1
                continue

            # -----------------------------------------
            # TELUGU QUESTION
            # -----------------------------------------

            question_te = get_value(
                item,
                "question_te",
                "question_telugu",
                "telugu_question",
                "question_t"
            )

            # -----------------------------------------
            # ENGLISH OPTIONS
            # -----------------------------------------

            option1 = get_value(
                item,
                "option1", "option_1", "Option1", "A", "a"
            )

            option2 = get_value(
                item,
                "option2", "option_2", "Option2", "B", "b"
            )

            option3 = get_value(
                item,
                "option3", "option_3", "Option3", "C", "c"
            )

            option4 = get_value(
                item,
                "option4", "option_4", "Option4", "D", "d"
            )

            # -----------------------------------------
            # TELUGU OPTIONS
            # -----------------------------------------

            option1_te = get_value(
                item,
                "option1_te",
                "option1_telugu",
                "option_1_te",
                "A_te",
                "a_te"
            )

            option2_te = get_value(
                item,
                "option2_te",
                "option2_telugu",
                "option_2_te",
                "B_te",
                "b_te"
            )

            option3_te = get_value(
                item,
                "option3_te",
                "option3_telugu",
                "option_3_te",
                "C_te",
                "c_te"
            )

            option4_te = get_value(
                item,
                "option4_te",
                "option4_telugu",
                "option_4_te",
                "D_te",
                "d_te"
            )

            # -----------------------------------------
            # OTHER FIELDS
            # -----------------------------------------

            answer = get_value(
                item,
                "answer",
                "correct_answer",
                "correct",
                "Answer"
            )

            subject = get_value(
                item,
                "subject",
                "Subject",
                default="General"
            )

            difficulty = get_value(
                item,
                "difficulty",
                "Difficulty",
                default="Medium"
            )

            source = get_value(
                item,
                "source",
                "Source",
                default=filename
            )

            if difficulty not in ["Medium", "Tough"]:
                difficulty = "Medium"

            # -----------------------------------------
            # FIND EXISTING QUESTION
            # -----------------------------------------

            existing = QuizQuestion.objects.filter(
                exam=exam,
                question=question_text
            ).first()

            # -----------------------------------------
            # UPDATE EXISTING TELUGU TRANSLATIONS
            # -----------------------------------------

            if existing:

                translation_fields = {
                    "question_te": question_te,
                    "option1_te": option1_te,
                    "option2_te": option2_te,
                    "option3_te": option3_te,
                    "option4_te": option4_te,
                }

                changed_fields = []

                for field, value in translation_fields.items():

                    # Do not erase an existing translation
                    # when the JSON field is empty.

                    if value and getattr(existing, field) != value:

                        setattr(existing, field, value)
                        changed_fields.append(field)

                if changed_fields:

                    existing.save(
                        update_fields=changed_fields
                    )

                    updated += 1

                else:

                    skipped += 1

                continue

            # -----------------------------------------
            # CREATE NEW QUESTION
            # -----------------------------------------

            try:

                QuizQuestion.objects.create(
                    exam=exam,

                    question=question_text,
                    question_te=question_te,

                    option1=option1,
                    option1_te=option1_te,

                    option2=option2,
                    option2_te=option2_te,

                    option3=option3,
                    option3_te=option3_te,

                    option4=option4,
                    option4_te=option4_te,

                    answer=answer,

                    subject=subject[:100],
                    difficulty=difficulty,
                    source=source[:200]
                )

                added += 1

            except Exception as e:

                print("ERROR importing question:", e)
                total_errors += 1

        print("ADDED:", added)
        print("UPDATED WITH TELUGU:", updated)
        print("SKIPPED/DUPLICATES:", skipped)

        total_added += added
        total_updated += updated
        total_skipped += skipped

    print()
    print("=" * 70)
    print("IMPORT COMPLETE")
    print("=" * 70)

    print("TOTAL ADDED:", total_added)
    print("TOTAL UPDATED:", total_updated)
    print("TOTAL SKIPPED:", total_skipped)
    print("TOTAL ERRORS:", total_errors)

    print("=" * 70)


if __name__ == "__main__":
    main()
