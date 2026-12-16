"""Compara el tiempo de cálculo completo de ambos motores con entradas idénticas."""
import argparse
import json
from pathlib import Path
import platform
from statistics import median
import sys
from time import perf_counter

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments import example_config, run_experiment
from particle_simulator import resolve_engine


def benchmark(key, repeat):
    config = example_config(key)
    engines = ('python', 'cpp')
    timings = {engine: [] for engine in engines}
    results = {}
    # Calentamiento fuera del tiempo medido. Alternar el orden reduce el sesgo.
    for i in range(repeat+1):
        for engine in engines if i % 2 else reversed(engines):
            start = perf_counter()
            result = run_experiment(config, engine=engine)
            elapsed = perf_counter() - start
            if result.extra['engine'] != engine:
                raise RuntimeError('El motor seleccionado no se ejecutó.')
            if i:
                timings[engine].append(elapsed)
            results[engine] = result.extra
    reference, accelerated = (results[name] for name in engines)
    times = {name: median(values) for name, values in timings.items()}
    return dict(example=key, seed=config.seed, bodies=config.parameters['bodies'],
                points=config.solver.points, median_seconds=times,
                speedup=times['python']/times['cpp'],
                max_position_difference=float(np.abs(reference['positions']-accelerated['positions']).max()),
                max_energy_difference=float(np.abs(reference['energy']-accelerated['energy']).max()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repeat', type=int, default=5)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.repeat < 1:
        parser.error('Elige al menos una repetición.')
    resolve_engine('cpp')
    cases = ['gas_dilute', 'gravity_disk', 'electric_cloud']
    report = dict(os=platform.system(), cpu=platform.machine(), python=platform.python_version(),
                  numpy=np.__version__, repetitions=args.repeat,
                  cases=[benchmark(key, args.repeat) for key in cases])
    text = json.dumps(report, indent=2, allow_nan=False)
    if args.output:
        args.output.write_text(text + '\n', encoding='utf-8')
    print(text)
