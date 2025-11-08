import os
import json
import time
import random
import argparse

from openai import OpenAI
from story import draft_story_for_kids, refine_story
from judge import judge_story, meets_thresholds

MODEL_NAME = "gpt-3.5-turbo"

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def call_model(
    prompt: str,
    max_tokens: int = 900,
    temperature: float = 0.7,
    retries: int = 2,
) -> str:
    """
    Uses the new OpenAI SDK (client.chat.completions.create).
    """
    if not client.api_key:
        raise RuntimeError("Please set OPENAI_API_KEY in your environment")

    last_err = None
    for attempt in range(retries + 1):
        try:
            resp = client.chat.completions.create(
                model=MODEL_NAME,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                temperature=temperature,
            )
            return resp.choices[0].message.content
        except Exception as e:
            last_err = e
            if attempt == retries:
                break
            time.sleep((2**attempt) + random.random())

    raise RuntimeError(f"OpenAI call failed after {retries + 1} attempts: {last_err}")


def parse_args():
    p = argparse.ArgumentParser(description="Bedtime story generator with judge")
    p.add_argument(
        "--prompt",
        type=str,
        default=None,
        help="Story request text. If omitted, will prompt interactively.",
    )
    p.add_argument(
        "--temperature",
        type=float,
        default=0.7,
        help="Sampling temperature for the storyteller.",
    )
    p.add_argument(
        "--max_tokens",
        type=int,
        default=1200,
        help="Max tokens for storyteller generations.",
    )
    p.add_argument(
        "--retries",
        type=int,
        default=2,
        help="Number of retry attempts on transient API errors.",
    )

    p.add_argument(
        "--save",
        action="store_true",
        default=True,
        help="Automatically saves the final story and report to story.txt and report.json",
    )

    return p.parse_args()


def main():
    args = parse_args()

    print("Requirement check")
    print(f"- Model name is {MODEL_NAME}")
    print("- API key is read from environment only")
    print("- Story prompt targets ages five to ten")
    print("- Judge will score the story and return a small JSON report")
    print(
        f"- CLI temperature={args.temperature}, max_tokens={args.max_tokens}, retries={args.retries}\n"
    )

    user_input = args.prompt or input("What kind of story do you want to hear? ")

    story = draft_story_for_kids(
        user_request=user_input,
        call_model=lambda prompt, **kw: call_model(
            prompt,
            max_tokens=args.max_tokens,
            temperature=args.temperature,
            retries=args.retries,
        ),
        temperature=args.temperature,
        max_tokens=args.max_tokens,
    )

    # First judge pass
    report = judge_story(story, call_model)
    ok, reasons = meets_thresholds(report)

    # One optional refine if pass bar not met
    if not ok and report.get("tips"):
        story = refine_story(
            story=story,
            judge_report=report,
            user_request=user_input,
            call_model=lambda prompt, **kw: call_model(
                prompt,
                max_tokens=args.max_tokens,
                temperature=0.6,  # steadier for edits
                retries=args.retries,
            ),
            temperature=0.6,
            max_tokens=args.max_tokens,
        )
        # Re judge after refinement
        report = judge_story(story, call_model)
        ok, reasons = meets_thresholds(report)

    # Optional safety scan, trigger one more refine if disallowed words appear
    DISALLOWED_WORDS = ["blood", "kill", "death", "scary", "monster", "ghost", "zombie"]

    def contains_disallowed(text: str) -> bool:
        return any(word in text.lower() for word in DISALLOWED_WORDS)

    if contains_disallowed(story):
        print("\nDisallowed word detected. Triggering one extra refine for safety...\n")
        story = refine_story(
            story=story,
            judge_report=report,
            user_request=user_input,
            call_model=lambda prompt, **kw: call_model(
                prompt,
                max_tokens=args.max_tokens,
                temperature=0.6,
                retries=args.retries,
            ),
            temperature=0.6,
            max_tokens=args.max_tokens,
        )
        report = judge_story(story, call_model)
        ok, reasons = meets_thresholds(report)

    # Initial output before user feedback
    print("\n--- Story ---\n")
    print(story)
    print("\n--- Judge Report ---\n")
    print(json.dumps(report, indent=2))

    # Ask for optional user feedback and treat it like an extra tip
    user_feedback = input(
        "\nWould you like to suggest any changes? (press Enter to skip)\n> "
    ).strip()
    if user_feedback:
        combined_report = dict(report)
        existing_tips = combined_report.get("tips", [])
        combined_report["tips"] = [*existing_tips, user_feedback]

        # Refine with combined tips (judge tips + user feedback)
        story = refine_story(
            story=story,
            judge_report=combined_report,
            user_request=user_input,
            call_model=lambda prompt, **kw: call_model(
                prompt,
                max_tokens=args.max_tokens,
                temperature=0.6,  # steadier for edits
                retries=args.retries,
            ),
            temperature=0.6,
            max_tokens=args.max_tokens,
        )

        # Re judge and show the updated results
        report = judge_story(story, call_model)
        ok, reasons = meets_thresholds(report)

        print("\n--- Updated Story (after user feedback) ---\n")
        print(story)
        print("\n--- Updated Judge Report ---\n")
        print(json.dumps(report, indent=2))

    # Final pass check
    print("\n--- Pass Check ---\n")
    if ok:
        print("Pass bar met")
    else:
        print("Pass bar not met")
        for r in reasons:
            print(f"- {r}")

    # Save option
    if args.save:
        with open("story.txt", "w", encoding="utf-8") as f:
            f.write(story.strip() + "\n")
        with open("report.json", "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
        print("\nFiles saved: story.txt and report.json\n")


if __name__ == "__main__":
    main()
