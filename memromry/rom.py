# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""ROM, the resident memory administrator: how he feels and what he says about it.

He speaks once when a screen opens and then keeps quiet. Lines are drawn from a shuffled pool,
so nothing repeats until every line for that situation has been used.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from string import Formatter

FILLING, CRITICAL = 80, 95                  # percent of the card in use
LAST_GIGABYTE = 1_000_000_000

LINES = {
    # The overview, by how full the card is
    "roomy": [
        "Loads of room in here!",
        "Look at all this space. I could take up ballroom dancing.",
        "Plenty of room. I've stopped sweating and everything.",
        "Room for more. I'm not hinting. I'm just saying it out loud.",
        "Spacious, tidy, calm. Who am I and what have you done with ROM?",
        "I counted the free space twice. Purely for enjoyment.",
        "Everything has a place, and there are places to spare.",
        "This is the good life. Quiet. Airy. Defragmented.",
    ],
    "filling": [
        "Things are getting a bit cramped.",
        "Making memories takes space.",
        "It's cosy. That's the word I'm choosing. Cosy.",
        "I'm not worried. This is just how my face goes.",
        "We could lose a game or two. Not the good ones. Obviously.",
        "I've started stacking things on top of other things.",
        "Still room. Not dancing room. Standing room.",
        "I have some suggestions. I always have suggestions.",
    ],
    "critical": [
        "My brain hurts.",
        "I'm fine. Everything is fine. Please help.",
        "I'm sitting on a save file. There's nowhere else to sit.",
        "Breathe in. No, wait, don't. There isn't the room.",
        "One more game and I'll have to hold it myself.",
        "If you need me, I'll be wedged behind the PlayStation games.",
        "This is not a drill. Well, it might be under all this.",
    ],
    "no-games": [
        "It's very quiet in here. Did we move house?",
        "No games yet. I've dusted, though.",
        "An empty card. So much potential. So little to file.",
    ],
    # Working
    "scanning": [
        "Hang on. Reading everything. Every single thing.",
        "Counting your memories. Please don't jog me.",
        "Glasses on. This is the part I'm good at.",
        "I only read. I never touch. I've got tiny hands anyway.",
        "Let's see what you've been keeping in here.",
        "Nine hundred and six, nine hundred and... oh. One.",
    ],
    "scanned": [
        "Done! I've looked at absolutely everything.",
        "All counted. I even enjoyed it.",
        "Finished! That was the best bit of my day.",
        "Ta-da! Memories: administered.",
    ],
    "error": [
        "I put the card down for one second...",
        "I've lost the card. It was right here. Wasn't it?",
        "No card, no memories. I feel oddly light.",
        "Something's not right. I don't think it was me.",
    ],
    # Lists
    "systems": [
        "That's a lot of {system}.",
        "{system} takes the crown. And most of the room.",
        "Biggest first. {system} likes the attention.",
        "I wouldn't call {system} greedy. Not to its face.",
        "Everyone gets a shelf. {system} got the wardrobe.",
        "Every system, in order of appetite.",
    ],
    "browse": [
        "Everything in here has been individually counted.",
        "Have a rummage. I know where it all goes.",
        "Biggest at the top. It's how I'd want to be told.",
        "Press X and I'll shuffle these into a new order.",
        "I alphabetised this once for fun. Try it.",
    ],
    "browse-big": [
        "I'm not saying they're bad memories. Just rather large ones.",
        "These are the big lads.",
        "I had to lift with my legs for this lot.",
        "A whole {share} of the card, right here.",
    ],
    "browse-small": [
        "Tiny! I could carry all of these in one go.",
        "Small games. Big hearts. Very easy to store.",
        "These barely weigh a thing. Leave them be.",
        "You could keep a thousand of these. Please don't test me.",
    ],
    "largest": [
        "The heavyweights. Mind your toes.",
        "If you're after space, it's mostly in here.",
        "{size} for one file. One! I had a sit down.",
        "Large files. Lovely, probably. But large.",
    ],
    "details": [
        "Here's the full story.",
        "Every detail I've got.",
        "I wrote this down very neatly.",
        "Names, sizes, places. My three favourite things.",
    ],
    "volumes": [
        "These are my rooms. I live in this one.",
        "One card is home. The others are holiday lets.",
        "I've measured them all. Twice.",
        "Cards! Little plastic houses for memories.",
    ],
    # Health check
    "healthy": [
        "I've looked everywhere. Apparently you're quite good at this.",
        "Nothing wrong at all. I'm almost disappointed.",
        "A clean bill of health. I'm framing it.",
        "No problems. I checked behind the N64 games too.",
    ],
    "checking": [
        "Still checking. Nobody panic. That's my job.",
        "Tapping each one gently and listening.",
        "Nearly there. I'm being thorough.",
    ],
    "poorly": [
        "Found a few things. Nothing we can't sort out.",
        "Some of these don't look well.",
        "Not to alarm you, but I've made a list.",
        "A couple of patients today.",
    ],
    "empty": [
        "I found a whole lot of nothing.",
        "Zero bytes. I checked with the good magnifying glass.",
        "All box, no game. I know the feeling.",
        "There is nothing in here. I've never seen so much of it.",
    ],
    "missing": [
        "There's a gap here. It's shaped like a disc.",
        "It says there's another file. There isn't another file.",
        "Half a pair. Like my socks. If I had socks.",
        "Somebody's wandered off.",
    ],
    "partial": [
        "This one stops in the middle of a",
        "Bit of it's missing. The end bit, mostly.",
        "The copy got interrupted. Happens to my thoughts too.",
        "Not finished. I'm trying not to let it bother me.",
    ],
    "compress": [
        "Have you heard of CHDs?",
        "Same game, less of it. Honestly, it's magic.",
        "We could fold these up a bit smaller.",
        "Breathe in, everyone. This is the squashing section.",
    ],
    # Suggestions
    "ideas": [
        "I've had some thoughts. Only if you want them.",
        "No pressure. I've just prepared five categories.",
        "Suggestions! Nothing happens unless you do it.",
        "I'd never throw anything out. I just point meaningfully.",
    ],
    "no-ideas": [
        "Nothing to suggest. You've left me with nothing to fret about.",
        "I tried to find a problem. I really tried.",
        "All good. I'll go and polish something.",
    ],
    "forgotten": [
        "Remember these? No? That's sort of my point.",
        "They've been very patient.",
        "Gathering dust. I can hear them sigh at night.",
        "You two used to be so close.",
    ],
    "questionable": [
        "I didn't rate them. I'm only passing it on.",
        "Not everybody's favourite. Might be yours, though.",
        "The critics were unkind. I was only a bit unkind.",
        "Every library has a few of these. It's character.",
    ],
    "heavy": [
        "I'm not saying they're bad memories. Just rather large ones.",
        "I tried to lift one. I regret it.",
        "Big ones. You'd notice if these moved out.",
        "These are taking up the whole sofa.",
    ],
    "compressed": [
        "Have you heard of CHDs?",
        "Same memories, smaller boxes.",
        "Nothing lost but the empty bits. I checked.",
        "It's not deleting. It's folding.",
    ],
    "precious": [
        "Don't touch these. Not that I would. I'm hugging them.",
        "The good stuff. I guard these personally.",
        "These ones are staying right here with me.",
        "I've memorised every one of these. It's my whole thing.",
    ],
    "protected": [
        "Got it. Nobody touches this one.",
        "Guarding it with my life. Or at least my boots.",
        "Straight onto the good shelf.",
    ],
    "released": [
        "Okay. It's just a regular memory again.",
        "Letting go. I'm fine. This is growth.",
    ],
    "dismissed": [
        "Fair enough. I won't mention it again.",
        "Consider it unsaid.",
        "Noted. You're keeping it. I respect that.",
    ],
    "restored": [
        "Oh good, we're talking about it again.",
        "Back on the list it goes.",
    ],
    "options": [
        "Make yourself comfortable. Adjust me as needed.",
        "Settings! Tiny levers! I love it here.",
        "You can turn me down. I won't take it personally. Much.",
    ],
}


def mood(percent: int, free: int) -> str:
    """How full the card feels: one of the first three groups of lines."""
    if percent >= CRITICAL or free < LAST_GIGABYTE:
        return "critical"
    return "filling" if percent >= FILLING else "roomy"


STANDING = {"roomy": "happy", "filling": "worried", "critical": "panic", "no-games": "confused",
            "scanned": "happy", "scanning": "scan", "error": "confused"}
SITTING = {"roomy": "sit", "filling": "sit-worried", "critical": "sit-panic",
           "healthy": "sit-joy", "checking": "sit-read", "poorly": "sit-worried",
           "empty": "sit-search", "missing": "sit-search", "partial": "sit-worried",
           "details": "sit-read", "ideas": "sit-think", "no-ideas": "sit-joy",
           "forgotten": "sit-think", "questionable": "sit-think", "heavy": "sit-worried",
           "precious": "sit-love", "protected": "sit-love", "dismissed": "sit",
           "largest": "sit-worried", "browse-big": "sit-worried", "restored": "sit-joy"}


class Script:
    """Hands out lines without repeating itself."""

    def __init__(self, seed: int | None = None):
        self._random = random.Random(seed)
        self._left: dict[str, list[str]] = {}

    def line(self, situation: str, fits: Callable[[str], bool] = bool, **facts: str) -> str:
        """The next line for a situation, skipping any that lack a fact or come out too long."""
        known = {name for name, value in facts.items() if value}
        for _ in range(2):
            pool = self._left.setdefault(situation, [])
            for index, text in enumerate(pool):
                if needs(text) <= known and fits(text.format(**facts)):
                    return pool.pop(index).format(**facts)
            fresh = list(LINES.get(situation, ()))
            self._random.shuffle(fresh)
            self._left[situation] = fresh
        return ""


def needs(text: str) -> set[str]:
    return {name for _, name, _, _ in Formatter().parse(text) if name}
