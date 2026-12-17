"""Review 17 client changes for payment and sharing scenes. Idempotent, called by patch_client.py."""


def apply(base, patch):
    sharing_menu(base/'messenger/promodemo/PromoDemoNoForwards.java', patch)
    price_star(base/'ui/PrivacyControlActivity.java', patch)


def sharing_menu(path, patch):
    """pm_noforwards: the menu keeps the width of its removed rows until it closes."""
    patch(path, """                for (View s : spacers) {
                    AndroidUtilities.removeFromParent(s);
                }
""", """                // One empty row stays with the width of the removed commands. Without it the last layout pass
                // narrows the menu and rewraps the text of the card below.
                for (int i = 1; i < spacers.size(); i++) {
                    AndroidUtilities.removeFromParent(spacers.get(i));
                }
""")


def price_star(path, patch):
    """message_privacy: the price above the slider carries the same star as the paid send button."""
    patch(path, """                                return LocaleController.formatPluralStringComma("Stars", val);
                            }
                            return LocaleController.formatNumber(val, ',');""",
          """                                return org.telegram.ui.Stars.StarsIntroActivity.replaceStars(LocaleController.formatPluralStringComma("Stars", val));
                            }
                            return LocaleController.formatNumber(val, ',');""")
