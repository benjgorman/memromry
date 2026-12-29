# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""Item icons on a 16 x 16 grid, one letter per pixel."""

import pygame

SIZE = 16
COLOURS = {
    "o": (58, 32, 92), "k": (30, 18, 52), "w": (255, 250, 255),
    "p": (255, 140, 188), "P": (255, 205, 224), "d": (206, 78, 138),
    "l": (184, 156, 250), "L": (222, 206, 255), "v": (128, 98, 206),
    "m": (134, 226, 190), "M": (206, 252, 232), "g": (72, 160, 138),
    "y": (255, 218, 128), "Y": (255, 242, 200), "a": (222, 156, 74),
    "b": (128, 194, 255), "B": (210, 236, 255), "s": (76, 130, 206),
}
ICONS = {
    "systems": """
        ................ ................ ................ ..oooooooooooo.. .oLLLLLLLLLLLLo. oLlkkkkkkkkkklvo
        oLwkMmmmmmmmkpvo owwwmmmmmmmmkdpo olwkmmMMmmmmkpvo ollkmmmmmmmgklvo oLlkmmmmmmggklvo ollkkkkkkkkkklvo
        .ovvvvvvvvvvvvo. ..oooooooooooo.. ................ ................""",
    "largest": """
        ................ ......oooo...... .....oLLLlo..... ....oLo..olo.... ....oLo..olo.... .....oLoolo.....
        ...oooooooooo... ..oLLLLLLLlvo... ..oLlllllllvo... .oLlkklklkllvo.. .oLlkkkklkklvo.. .oLlklklkkklvo..
        oLllklklkkllllvo olllllllllllvvvo ovvvvvvvvvvvvvvo .oooooooooooooo.""",
    "ideas": """
        .....oooooo..... ...ooYYYYyyoo... ..oYYYYyyyyyyo.. .oYYYyyyyyyyyao. .oYYyyayyayyyao. .oYyyyyaayyyyao.
        .oyyyyyaayyyyao. .oyyyyyaayyyaao. ..oyyyyaayyyao.. ...oyyyaayyao... ....oyyaayao.... ....oLLLLlvo....
        ....ovvvvvvo.... ....oLLLLlvo.... .....ovvvvo..... ......oooo......""",
    "health": """
        ................ ..oooo....oooo.. .oPPppo..oppppo. oPPppppoopppppdo oPpppppppppppddo oppppwpppppppddo
        opppwwpppwppppdo wwwwwpwppwwwwwwo opppppwpwwpppddo .oppppwwwpppddo. ..oppppwpppddo.. ...opppwppddo...
        ....opppddddo... .....oppddo..... ......oddo...... .......oo.......""",
    "cards": """
        ...ooooooooo.... ..oBBBBBBBBbo... .oByayayaybbso.. .oByayayaybbbso. .oByayayaybbbso. .oBbbbbbbbbbbso.
        .oBbbbbbbbbbbso. .oBwwwwwwwwwbso. .oBwkkwkkwwwbso. .oBwkwwkwkwwbso. .oBwwkwkwkwwbso. .oBwkkwkkwwwbso.
        .oBwwwwwwwwwbso. .oBbbbbbbbbbbso. .ossssssssssso.. ..oooooooooooo..""",
    "options": """
        ................ ...oo.....oo.... ..oLvo...oLvo... ..oLvo...oLvo... ..oLvo..oPPpdo.. ..oLvo..oPpppdo.
        ..oLvo..opppddo. .oMMmgo..oddoo.. oMMmmmgooLvo.... ommmmmgooLvo.... .ommmgo.oLvo.... ..oggo..oLvo....
        ..oLvo..oLvo.... ..oLvo..oLvo.... ...oo....oo..... ................""",
    "forgotten": """
        ................ ....oooooo...... ...oLLLLlloo.... ..oLLLlloo...... .oLLLllo....oo.. .oLLllo....oYyo.
        oLLlllo...oYyyyo oLllllo....oyao. oLllllo.....oo.. ollllllo.....oo. ollllllvo...oYyo .olllllvvooooyao
        .olllllvvvvvooo. ..ovvvvvvvvvo... ...ooovvvvoo.... ......oooo......""",
    "questionable": """
        .......oo....... ......oYYo...... ......oYYo...... .....oYYvvo..... .....oYYvvo..... .oooooYvvvooooo.
        oYYYYYYYvvvvvvvo .oYYYYYyvvvvvvo. ..oYYYyyvvvvvo.. ...oyyyyvvvvo... ...oyyyyvvvvo... ..oyyyyyvvvvvo..
        ..oyyyaaovvvvvo. .oyyaao..oovvvo. .oaaoo.....oovvo ..oo.........oo.""",
    "compressed": """
        ................ .....oooooo..... .....oLLLLo..... oo...oPppdo...oo omo..oPppdo..omo oMmo.olllvo.omMo
        oMmmoolllvoommMo oMmmmolllvommmMo oMmmoolllvoommMo oMmo.olllvo.omMo ogo..olllvo..ogo oo...olllvo...oo
        .....ovvvvo..... .....oooooo..... ................ ................""",
    "precious": """
        ................ ...oooooooooo... ..oYYYYYYYyyyo.. .oYYyyyyyyyyyao. .oYyooooooooyao. ooooPPpoPPpdoooo
        oYyoPppppppdoyao oYyopppppppdoyao oYyyopppppdoyyao oYyyyopppdoyyyao oYyyyyopdoyyyyao oyyyyyyooyyyyyao
        oyyyyyyyyyyyyaao oaaaaaaaaaaaaaao .oooooooooooooo. ................""",
    "cart": """
        ................ ..oooooooooooo.. .oLLLLLLLLLLLvo. .oLlvlvlvlvlvvo. .oLllllllllllvo. .oLookkkkkkoolo.
        .oLoPPppppppolo. .oLoPppppdppolo. .oLopppwwpppolo. .oLoppwwwwppolo. .oLodpppppddolo. .oLoooooooooolo.
        .oLllllllllllvo. ..ovllllllllvo.. ...oyayayayao... ...oooooooooo...""",
    "disc": """
        .....oooooo..... ...ooBBBLLLoo... ..oBBBBLLLLLLo.. .oBBBBBLLLLLPPo. .oBBBBLLLLLPPPo. oBBBBLoooooPPPpo
        oBBBLLowwwoPPppo obBLLLowkwoPpppo obLLLLowwwopppdo olLLLLooooopppdo .olLLLLPPPPppdo. .olllLPPPPpppdo.
        ..olllPPpppppo.. ...oollppppoo... .....oooooo..... ................""",
    "folder": """
        ................ ................ .ooooooo........ oYYYYYYyo....... oYyyyyyyooooooo. oYyyyyyyyyyyyyao
        ooooooooooooooao oYYYYYYYYYYYyyao oYyyyyyyyyyyyyao oYyyyyyyyyyyyyao oyyyyyyyyyyyyyao oyyyyyyyyyyyyyao
        oyyyyyyyyyyyyaao oaaaaaaaaaaaaaao .oooooooooooooo. ................""",
    "file": """
        ..ooooooooo..... ..owwwwwwwLoo... ..owwwwwwwLwLo.. ..owwwwwwwoooLo. ..owllllwwwwwLo. ..owwwwwwwwwwLo.
        ..owlllllllwwLo. ..owwwwwwwwwwLo. ..owllllllllwLo. ..owwwwwwwwwwLo. ..owllllllwwwLo. ..owwwwwwwwwwLo.
        ..owwwwwwwwwwLo. ..oLLLLLLLLLLLo. ..ooooooooooooo. ................""",
    "art": """
        ................ oooooooooooooooo oYYYYYYYYYYYYYao oYkkkkkkkkkkkkao oYkbbbbbbbYYbkao oYkbbbbbbbYYbkao
        oYkbbbmbbbbbbkao oYkbbmmmbbbmbkao oYkbmmmmmbmmmkao oYkmmmmmmmmmmkao oYkggmmmmmmggkao oYkggggggggggkao
        oYkkkkkkkkkkkkao oaaaaaaaaaaaaaao oooooooooooooooo ................""",
    "save": """
        ................ .ooooooooooooo.. oMMokkkkkkkommo. oMmokMMMkkkommmo oMmokMMMkkkommgo oMmokkkkkkkommgo
        oMmooooooooommgo oMmmmmmmmmmmmmgo oMmoooooooooomgo oMmowwwwwwwwomgo oMmowllllllwomgo oMmowwwwwwwwomgo
        oMmowlllllwwomgo ogmowwwwwwwwoggo .oooooooooooooo. ................""",
    "shield": """
        .......oo....... .....ooMMoo..... ..oooMMMmmmooo.. .oMMMMMmmmmmmgo. .oMMMMmmmmmwmgo. .oMMMmmmmmwwmgo.
        .oMMmmmmmwwmmgo. .oMwwmmmwwmmmgo. .oMmwwmwwmmmggo. ..ommwwwmmmmgo.. ..ommmwmmmmggo.. ...ommmmmmggo...
        ....ommmmggo.... .....ommggo..... ......oggo...... .......oo.......""",
}


def draw(name: str) -> pygame.Surface:
    part = pygame.Surface((SIZE, SIZE), pygame.SRCALPHA)
    rows = ICONS[name].split()
    assert len(rows) == SIZE and all(len(row) == SIZE for row in rows), \
        (name, len(rows), [(i, len(r)) for i, r in enumerate(rows) if len(r) != SIZE])
    for y, row in enumerate(rows):
        for x, key in enumerate(row):
            if key != ".":
                part.set_at((x, y), COLOURS[key])
    return part
