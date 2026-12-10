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
from command_line_interface import CLI
from dungeon_ui import DungeonUI, is_interactive_terminal, clear_interactive_screen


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

            # command = input("Enter Command (or 'quit' to exit)> ")

            # Exit command sent
            if command.lower() == "quit":
                break

            # Process command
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
