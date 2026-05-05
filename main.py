"""
Entry point — run with:  python main.py
"""

from agent import AgentRunner


def main() -> None:
    runner = AgentRunner()
    runner.start()


if __name__ == "__main__":
    main()
