"""In-memory exhibit rack for a fictional design exercise."""

class Rack:
    def __init__(self):
        self.cards = {}

    def reserve(self, slot, card):
        self.cards[slot] = card
