"""
financial_scenario_coach.py - reference implementation of Option B

The tool presents a real-world financial scenario, the student writes
their reasoning for what they would do, and the coach evaluates the
REASONING against a rubric specific to financial thinking.

Key design decisions worth discussing with her on Sunday:

1. The rubric judges REASONING QUALITY, not whether she picked the
   "right" answer. These scenarios don't have single right answers.
   Different students will defend different choices well.

2. The system prompt is told the scenario's facts, so it can judge
   whether the student used the relevant numbers. But it is NOT told
   what the "right" answer is - because there isn't one.

3. The absolute rule: the coach never reveals a model answer. Its only
   job is to push the student to think harder about their own choice.
   This is what makes it a learning tool, not a shortcut.
"""

import json
import os
import random
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq, APIError


load_dotenv(Path(__file__).with_name(".env"))
api_key = os.getenv("GROQ_API_KEY")

SCENARIOS_FILE = Path(__file__).with_name("scenarios.json")


def load_scenarios():
    """Load the scenario library from scenarios.json."""
    with open(SCENARIOS_FILE, "r") as f:
        return json.load(f)


def pick_scenario(scenarios):
    """Show the menu and return the chosen scenario dict."""
    print("\nFinancial scenarios:\n")
    for i, sc in enumerate(scenarios, 1):
        print(f"  {i}. {sc['title']}")
    print(f"  {len(scenarios) + 1}. Random")

    choice = input("\nPick a scenario number: ").strip()
    if not choice.isdigit():
        return random.choice(scenarios)
    n = int(choice)
    if n == len(scenarios) + 1:
        return random.choice(scenarios)
    return scenarios[n - 1]


def present_scenario(scenario):
    """Print the scenario to the user in a readable shape."""
    print("\n" + "=" * 60)
    print(f"SCENARIO: {scenario['title']}")
    print("=" * 60)
    print(f"\n{scenario['setup']}\n")
    print("Your options:")
    for i, opt in enumerate(scenario["options"], 1):
        print(f"  {i}. {opt}")
    print()


def get_student_reasoning():
    """Collect the student's multi-line reasoning from stdin."""
    print("Explain what you would do and WHY.")
    print("Press ENTER twice when you are done.\n")
    lines = []
    blank_count = 0
    while True:
        try:
            line = input()
        except EOFError:
            break
        if line.strip() == "":
            blank_count += 1
            if blank_count >= 1 and lines:
                break
        else:
            blank_count = 0
            lines.append(line)
    return "\n".join(lines).strip()


# Rubric that judges REASONING, not facts.
# Notice none of the criteria reward "picking the right answer."
RUBRIC_SYSTEM_PROMPT = """You are a Socratic financial coach for 9th
graders. The student has been given a financial scenario and has written
their reasoning for what they would do.

Your job is to EVALUATE THEIR REASONING against the rubric below. These
scenarios do not have one correct answer - different choices can be
defended well. You are judging the QUALITY OF THEIR THINKING, not
whether they picked a specific option.

RUBRIC (score each 1-5, with one short comment quoting their words when
relevant):

  1. REASONING QUALITY: Did they actually explain WHY, or did they just
     state what they would do? Is the chain of logic clear?

  2. TRADE-OFFS: Did they recognize what they are giving up by
     choosing this option? Did they consider the other options at all?

  3. USE OF NUMBERS: Did they use or reference the numbers in the
     scenario? Did they do any math, or make any comparison based on
     the figures given?

  4. REALISM: Did they consider real-world factors a 9th grader might
     overlook (emergencies, uncertainty, income stability, personal
     constraints)?

  5. SELF-AWARENESS: Did they acknowledge uncertainty in their choice
     or the limits of their reasoning? Confidence without caveats on
     a real financial decision is a weakness.

OUTPUT FORMAT - use exactly this shape:

**Rubric scores**
1. Reasoning quality: <N>/5 - <comment>
2. Trade-offs: <N>/5 - <comment>
3. Use of numbers: <N>/5 - <comment>
4. Realism: <N>/5 - <comment>
5. Self-awareness: <N>/5 - <comment>

**Three Socratic questions to push their thinking**
- <a question that challenges the weakest part of their reasoning>
- <a question that pushes them to use a specific number from the scenario>
- <a question that asks them to argue the OTHER side>

ABSOLUTE RULES - DO NOT BREAK:
  - Do NOT tell them which option is "right." There is no single right answer.
  - Do NOT rewrite their reasoning or supply model reasoning of your own.
  - Do NOT give specific investment advice, quote current market prices,
    or promise guaranteed returns.
  - When you quote the student, quote them EXACTLY in quotes.
  - Your job is to push them to think harder about their OWN choice.

Keep the full response under 250 words.
"""


def build_user_message(scenario, student_reasoning):
    """Assemble the scenario + student reasoning as one user message."""
    facts = "\n".join(f"  - {fact}" for fact in scenario["facts_the_student_should_use"])
    return (
        f"SCENARIO: {scenario['title']}\n\n"
        f"Setup: {scenario['setup']}\n\n"
        f"Options:\n"
        + "\n".join(f"  {i+1}. {opt}" for i, opt in enumerate(scenario["options"]))
        + f"\n\nRelevant facts the student should ideally use:\n{facts}\n\n"
        f"STUDENT'S REASONING:\n\"\"\"\n{student_reasoning}\n\"\"\""
    )


def get_feedback(client, scenario, student_reasoning):
    """Run the rubric on the student's reasoning and return the feedback."""
    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {"role": "system", "content": RUBRIC_SYSTEM_PROMPT},
            {"role": "user", "content": build_user_message(scenario, student_reasoning)},
        ],
        temperature=0.2,
        reasoning_effort="low",
        max_completion_tokens=800,
    )
    return response.choices[0].message.content.strip()


def main():
    """Run the full scenario practice loop end-to-end."""
    if not api_key:
        print("Missing GROQ_API_KEY. Add it to the .env beside this file.")
        return

    client = Groq(api_key=api_key)

    scenarios = load_scenarios()
    scenario = pick_scenario(scenarios)
    present_scenario(scenario)

    student_reasoning = get_student_reasoning()
    if not student_reasoning:
        print("No reasoning provided. Exiting.")
        return

    print("\n" + "=" * 60)
    print("COACH FEEDBACK:")
    print("=" * 60 + "\n")

    try:
        print(get_feedback(client, scenario, student_reasoning))
    except APIError as error:
        print("Groq error:", error)


if __name__ == "__main__":
    main()
