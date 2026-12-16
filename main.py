"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: October 26, 2026
Due Date: Multiple Due Dates
Course: CPSC 520
Professor: Dr. Schwesinger
Assignment: Text Based RPG
Filename: main.py
Purpose: Runs the command line interface.
"""

# Imports
# from commands import CLI
from commands.command_line_interface import CLI
from ui import (
    DungeonUI,
    MultiplayerUI,
    is_interactive_terminal,
    clear_interactive_screen,
)


def main():
    # Create command line interface
    main_cli = CLI()
    if is_interactive_terminal():
        clear_interactive_screen()
        print(DungeonUI().render_title_screen())
    try:
        while True:

            try:
                command = input("> ") if is_interactive_terminal() else input()
            except EOFError:  # File redirection fix
                break

            # Exit command sent
            if command.lower() == "quit":
                break

            # Enter multiplayer without modifying the single-player game state.
            if command.strip().lower() == "multiplayer":
                try:
                    if MultiplayerUI().run():
                        break
                except EOFError:
                    break

                if is_interactive_terminal():
                    clear_interactive_screen()
                    print(DungeonUI().render_title_screen())
                continue

            # Process single-player command
            main_cli.process_command(command)

    # Handle keybaord interrupt
    except KeyboardInterrupt:
        pass

    # Finally with good bye screen
    finally:
        if is_interactive_terminal():
            clear_interactive_screen()
            print(DungeonUI().render_goodbye_screen())
        else:
            print("Thank you for playing!")


if __name__ == "__main__":
    main()
