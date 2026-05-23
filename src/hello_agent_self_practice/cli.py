"""Command line entrypoint."""

from __future__ import annotations

import argparse
import sys

from .agent import GeneralAgent
from .llm_client import LLMClient
from .memory import SessionMemory
from .memory.serializers import compact_json
from .tools.google_maps_routes import diagnose_google_maps_routes_api


def build_agent(debug: bool = False) -> GeneralAgent:
    memory = SessionMemory()
    llm = LLMClient()
    return GeneralAgent(llm_client=llm, memory=memory, debug=debug)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the Hello Agent self-practice app.")
    parser.add_argument("question", nargs="*", help="Question to ask the agent. If omitted, starts interactive mode.")
    parser.add_argument("--debug", action="store_true", help="Print ReAct steps and observations.")
    args = parser.parse_args(argv)

    agent = build_agent(debug=args.debug)

    if args.question:
        question = " ".join(args.question).strip()
        print(agent.run(question))
        return 0

    print("Interactive mode. Type :quit to exit, :memory to inspect session memory, :skills to list loaded skills.")
    print("Diagnostics: :diagnose-google-maps")
    while True:
        try:
            user_input = input("\n你: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0

        if not user_input:
            continue
        if user_input in {":quit", ":exit"}:
            return 0
        if user_input == ":memory":
            print(agent.memory.dump())
            continue
        if user_input == ":skills":
            print("\n".join(agent.skill_loader.list_skill_names()))
            continue
        if user_input == ":diagnose-google-maps":
            print(compact_json(diagnose_google_maps_routes_api(), 5000))
            continue

        answer = agent.run(user_input)
        print(f"\n助手: {answer}")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
