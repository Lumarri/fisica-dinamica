"""El motor acelerado comparte semillas, contratos de salida y controles con NumPy."""
import unittest
from unittest.mock import patch

import numpy as np

from experiments import ExperimentConfig, example_config, run_experiment
from models import SolverSettings
from particle_simulator import HAS_NATIVE, native, resolve_engine


class EngineSelectionTests(unittest.TestCase):
    def test_unavailable_engine_is_optional_but_explicit_request_is_strict(self):
        with patch('particle_simulator.HAS_NATIVE', False):
            config = ExperimentConfig(model='gas_box', duration=.5, parameters={'bodies': 2},
                                      solver=SolverSettings(points=200))
            self.assertEqual(run_experiment(config).extra['engine'], 'python')
            with self.assertRaises(ValueError):
                run_experiment(config, engine='cpp')
        with self.assertRaises(ValueError):
            resolve_engine('unknown')


@unittest.skipUnless(HAS_NATIVE, 'Requiere el entorno con C++')
class NativeTests(unittest.TestCase):
    def test_gas_wall_impulse_and_collisions(self):
        config = example_config('gas_fast')
        config.duration = 2
        config.solver = SolverSettings(points=300)
        a, b = [run_experiment(config, engine=e) for e in ['python', 'cpp']]
        self.assertEqual(b.extra['engine'], 'cpp')
        self.assertGreater(b.dataframe().collisions.iloc[-1], 0)
        np.testing.assert_array_equal(a.dataframe().collisions, b.dataframe().collisions)
        np.testing.assert_allclose(a.dataframe().wall_pressure_Pa, b.dataframe().wall_pressure_Pa,
                                   atol=1e-11)
        for field in ['positions', 'velocities', 'energy', 'momentum_balance']:
            np.testing.assert_allclose(a.extra[field], b.extra[field], atol=1e-9)

    def test_verlet_reproduces_both_force_laws_and_half_step(self):
        for key in ['electric_cloud', 'gravity_disk']:
            with self.subTest(example=key):
                config = example_config(key)
                config.duration = 1.5
                config.solver = SolverSettings(points=210)
                a, b = [run_experiment(config, engine=e) for e in ['python', 'cpp']]
                for field in ['positions', 'velocities', 'energy', 'angular', 'momentum',
                              'refinement_positions']:
                    np.testing.assert_allclose(a.extra[field], b.extra[field], atol=1e-10)
                self.assertEqual(a.dataframe().columns.tolist(), b.dataframe().columns.tolist())

    def test_native_boundary_rejects_bad_buffers_and_steps(self):
        x = np.zeros((3, 3))
        t = np.linspace(0, 1, 200)
        for v, grid in [(x[:-1],t), (x,t[::-1]), (x,t.reshape(10,20)), (x,t[:1])]:
            with self.assertRaises(ValueError):
                native.gas(x, v, grid, 2., .05, 1., .01)
        with self.assertRaises(ValueError):
            native.cloud(x, x, t, np.ones(2), 1., 1., .1, True, .01, 1)
        with self.assertRaises(ValueError):
            native.gas(x, x, t, 2., .05, 1., 0.)

    def test_two_body_collision_does_not_mutate_source_arrays(self):
        x = np.array([[-.2,0.,0.], [.2,0.,0.]])
        v = np.array([[1.,0.,0.], [-1.,0.,0.]])
        t = np.linspace(0,.2,11)
        _, history, _, counts, _, _ = native.gas(x,v,t,2.,.1,1.,.005)
        np.testing.assert_allclose(history[-1], -v)
        np.testing.assert_allclose(history[0], v)
        np.testing.assert_allclose(x[:,0], [-.2,.2])
        self.assertEqual(counts[-1], 1)
