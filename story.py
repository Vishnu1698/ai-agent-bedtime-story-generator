def classify_request(user_request: str) -> str:
    """
    Very small heuristic classifier used only to tailor tone.
    Returns one of: bedtime_calm, adventure, animals, science_fun, fantasy, custom
    """
    text = user_request.lower()
    if any(w in text for w in ["sleep", "bed", "calm", "dream", "night"]):
        return "bedtime_calm"
    if any(w in text for w in ["dragon", "castle", "magic", "wizard", "fairy"]):
        return "fantasy"
    if any(w in text for w in ["space", "planet", "stars", "science"]):
        return "science_fun"
    if any(w in text for w in ["adventure", "quest", "explore", "journey"]):
        return "adventure"
    if any(w in text for w in ["cat", "dog", "bear", "lion", "tiger", "animal"]):
        return "animals"
    return "custom"


def build_story_guide(category: str) -> str:
    """
    Returns a concise guide string that enforces age suitability and tone.
    """
    base_rules = (
        "You are a friendly children story writer for ages five to ten. "
        "Use simple words and a warm gentle tone. "
        "Write a clear beginning, middle, and end that a young reader can follow. "
        "Target five hundred to seven hundred fifty words unless the user asks otherwise. "
        "Avoid fear and avoid violence. "
        "Encourage kindness, curiosity, and a calm closing thought. "
        "Include two or three short dialogues."
    )

    if category == "bedtime_calm":
        extras = (
            " Keep the pacing slow and soothing. "
            " Use soft imagery like stars, moonlight, and quiet rooms. "
            " End with a peaceful wind down."
        )
    elif category == "adventure":
        extras = (
            " Keep stakes gentle and safe. "
            " Focus on teamwork, discovery, and problem solving."
        )
    elif category == "animals":
        extras = (
            " Use friendly animal characters with kind behavior. "
            " Add small facts only if they are easy to understand."
        )
    elif category == "science_fun":
        extras = (
            " Add playful curiosity about how things work. "
            " Use very simple explanations with one sentence facts."
        )
    elif category == "fantasy":
        extras = (
            " Use light wonder and cheerful magic. "
            " No scary scenes. Keep everything kind and safe."
        )
    else:
        extras = ""

    return base_rules + extras


def draft_story_for_kids(
    user_request: str,
    call_model,
    temperature: float = 0.7,
    max_tokens: int = 1200,
) -> str:
    """
    Drafts a single pass story for ages five to ten using a category tailored guide.
    """
    category = classify_request(user_request)
    guide = build_story_guide(category)

    # very small temperature nudge for bedtime stories
    t = 0.55 if category == "bedtime_calm" else temperature

    # light arc scaffold to help structure the plot
    arc = (
        "Story plan:\n"
        "  Setup: introduce the main character and the goal.\n"
        "  Middle: a gentle challenge that teaches a kind lesson.\n"
        "  Resolution: solve the challenge with empathy and finish calmly.\n"
    )

    prompt = f"{guide}\n\n{arc}\nUser request:\n{user_request}\n\nWrite the story now."
    return call_model(prompt, max_tokens=max_tokens, temperature=t)


def refine_story(
    story: str,
    judge_report: dict,
    user_request: str,
    call_model,
    temperature: float = 0.6,
    max_tokens: int = 1200,
) -> str:
    """
    Rewrite the story once using the judge tips.
    Keeps age suitability constraints, names, and setting.
    """
    tips = judge_report.get("tips", [])
    if not tips:
        return story

    tips_text = "\n".join(f"- {str(t).strip()}" for t in tips if str(t).strip())

    guide = (
        "You are revising a children story for ages five to ten. "
        "Use simple words and a warm gentle tone. "
        "Keep a clear beginning, middle, and end. "
        "Avoid fear and violence. "
        "End with a calm closing thought. "
        "Preserve the user intent, character names, and setting unless a tip requires change. "
        "Address every tip explicitly."
    )

    prompt = (
        f"{guide}\n\n"
        f"User request:\n{user_request}\n\n"
        f"Tips and feedback to apply carefully:\n{tips_text}\n\n"
        f"Current story:\n{story}\n\n"
        "Rewrite the story now, making sure to incorporate every suggestion clearly "
        "while keeping the tone age-appropriate, gentle, and imaginative. "
        "If a suggestion asks for humor or playfulness, add small, funny interactions "
        "or dialogue that fit the story naturally."
    )

    return call_model(prompt, max_tokens=max_tokens, temperature=temperature)
