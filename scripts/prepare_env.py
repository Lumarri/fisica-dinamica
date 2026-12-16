"""Crea entornos locales independientes con el Python que ejecuta este script."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parents[1]
PROFILES = {'python': '.venv', 'cpp': '.venv-cpp', 'build': '.venv-build'}


def prepare(profile):
    if sys.version_info < (3, 11):
        raise SystemExit('Dynamis requiere Python 3.11 o posterior.')
    target = ROOT / PROFILES[profile]
    python = target / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    if not python.is_file():
        venv.EnvBuilder(with_pip=True).create(target)
    requirements = 'requirements-build.txt' if profile == 'build' else 'requirements.txt'
    subprocess.run([python, '-m', 'pip', 'install', '-r', requirements], check=True, cwd=ROOT)
    if profile != 'python':
        # Reconstruye solo el módulo local al cambiar las fuentes C++.
        subprocess.run([python, '-m', 'pip', 'install', '--no-deps', '--force-reinstall',
                        './native'], check=True, cwd=ROOT)
        subprocess.run([python, '-c', 'from particle_simulator import resolve_engine; resolve_engine("cpp")'],
                       check=True, cwd=ROOT)
    subprocess.run([python, '-m', 'pip', 'check'], check=True, cwd=ROOT)
    print(f'Entorno listo en {target}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profile', choices=PROFILES)
    prepare(parser.parse_args().profile)
