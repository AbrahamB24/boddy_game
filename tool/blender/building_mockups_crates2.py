"""The picked crate designs as built into the kit (F.crate kinds), 2026-12-13."""


def register(CONCEPTS, SIZES, ns):
    F, G = ns.F, ns.G
    names = {1: 'Plankenkiste mit Latten', 2: 'Lattenkiste', 3: 'Offene Apfelkiste', 6: 'Eisenbeschlagen',
             9: 'Balkenkiste mit Füllungen', 4: 'Truhe, ausgearbeitet'}

    def make(k):
        def run(M):
            F.box(0, 0, G - 0.01, 1.6, 1.0, 0.01, M['stone_dk'] if 'stone_dk' in M else M['planks'], bevel=0)
            F.crate(M, -0.35, 0.0, 0.42, 0.0, z=G, kind=k)
            F.crate(M, 0.3, 0.14, 0.2, 0.0, z=G, kind=k)
            F.crate(M, 0.58, 0.1, 0.2, 0.5, z=G, kind=k)
            F.crate(M, 0.35, -0.16, 0.2, 0.3, z=G, kind=k)
            F.crate(M, 0.44, 0.12, 0.17, 0.2, z=G + 0.2, kind=k)
        return run
    CONCEPTS['crates2'] = [(names[k], make(k), (2, 2)) for k in (1, 2, 3, 6, 9, 4)]
    SIZES['crates2'] = (2, 2)
