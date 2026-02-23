from __future__ import annotations

import argparse
import asyncio
import sys

from scriptedllm.core.engine import ScriptedEngine


async def run_interactive(engine: ScriptedEngine, user_id: str = "cli_user") -> None:
    print(f"ScriptedLLM interactive mode. Type 'quit' to exit, 'reset' to restart.\n")

    state = engine.fsm.get_state(engine.fsm.initial_state)
    if state.message:
        greeting = engine._render_template(state.message)
        print(f"Bot: {greeting}\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not user_input:
            continue
        if user_input.lower() == "quit":
            print("Goodbye!")
            break
        if user_input.lower() == "reset":
            engine.reset_session(user_id)
            state = engine.fsm.get_state(engine.fsm.initial_state)
            if state.message:
                print(f"\nBot: {engine._render_template(state.message)}\n")
            continue

        response = await engine.process(user_id=user_id, text=user_input)

        if not response.validated:
            print(f"Bot: {response.text}")
            print(f"  [!] Validation failed: {', '.join(response.violations)}")
        else:
            print(f"Bot: {response.text}")

        print(f"  [state: {response.state}, intent: {response.intent}]\n")


def main():
    parser = argparse.ArgumentParser(description="ScriptedLLM - Constrained dialog agent")
    subparsers = parser.add_subparsers(dest="command")

    run_parser = subparsers.add_parser("run", help="Run a scenario interactively")
    run_parser.add_argument("scenario", help="Path to scenario YAML file")

    args = parser.parse_args()

    if args.command == "run":
        engine = ScriptedEngine.from_yaml(args.scenario)
        asyncio.run(run_interactive(engine))
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
