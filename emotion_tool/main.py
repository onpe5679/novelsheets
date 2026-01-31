"""Main entry point for Visual Novel Expression Assigner GUI"""

from .gui import EmotionAssignerApp


def main():
    """Launch the GUI application"""
    app = EmotionAssignerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
