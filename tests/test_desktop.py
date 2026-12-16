import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import tempfile
import time
import unittest
import numpy as np
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import Qt, QEventLoop, QTimer, QPoint
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from desktop import MainWindow, setup_style
from experiments import ExperimentConfig, run_experiment
from models import SolverSettings
from catalog import MODELS


class DesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        setup_style(cls.app)

    def setUp(self):
        self.window = MainWindow(auto_run=False)
        self.window.show()
        self.app.processEvents()

    def tearDown(self):
        self.wait_worker()
        self.window.close()
        self.app.processEvents()

    def wait_worker(self):
        if self.window.worker is None:return
        loop=QEventLoop();timer=QTimer();timer.setSingleShot(True)
        timer.timeout.connect(loop.quit);self.window.worker.finished.connect(loop.quit)
        timer.start(20000);loop.exec();timer.stop()

    def test_all_models_draw_native_scene_series_formulas_and_planes(self):
        for model in MODELS:
            with self.subTest(model=model):
                c = ExperimentConfig(model=model, duration=1, count=100,
                                     solver=SolverSettings(points=200))
                self.window.apply_config(c)
                self.window.accept_result(run_experiment(c))
                for canvas in [self.window.scene, self.window.analysis, self.window.formulas]:
                    canvas.draw()
                self.app.processEvents()
                entries=list(self.window.dynamic_fields.values())
                for i,entry in enumerate(entries):
                    for other in entries[i+1:]:self.assertFalse(entry.geometry().intersects(other.geometry()))
                self.assertEqual(len(self.window.scene.plane_artists), 3)
                self.assertEqual(self.window.dynamic_form.rowCount(),len(MODELS[model].parameters))
                if model in {'pendulum','double_pendulum','projectile','orbit','em_particle','rutherford','two_body','gas_box','nbody'}:
                    ax=self.window.scene.ax
                    spans=[b-a for a,b in [ax.get_xlim(),ax.get_ylim(),ax.get_zlim()]]
                    self.assertAlmostEqual(spans[0],spans[1],places=7)
                    self.assertAlmostEqual(spans[0],spans[2],places=7)
                for name in ['Plano XY', 'Plano XZ', 'Plano YZ']:
                    self.window.view_selector.setCurrentText(name)
                self.window.planes_check.setChecked(False)
                self.assertFalse(any(a.get_visible() for a in self.window.scene.plane_artists))
                self.assertTrue(self.window.csv_button.isEnabled())
                self.assertFalse(self.window.dirty)
                self.window.timeline.setValue(100)
                prefix='n = ' if model in {'logistic','henon'} else 'x = ' if model=='quantum_barrier' else 'u = ' if model=='surface' else 'paso = ' if model=='graph_routes' else 't = '
                self.assertIn(prefix, self.window.time_label.text())

    def test_background_simulation_from_run_button(self):
        c = ExperimentConfig(duration=1, solver=SolverSettings(points=200))
        self.window.apply_config(c)
        QTest.mouseClick(self.window.run_button, Qt.MouseButton.LeftButton)
        self.wait_worker()
        self.assertIsNone(self.window.worker)
        self.assertIsNotNone(self.window.result)
        self.assertFalse(self.window.dirty)
        self.assertTrue(self.window.sidebar.isEnabled())

    def test_changed_parameters_disable_stale_result_exports(self):
        c = ExperimentConfig(duration=1, solver=SolverSettings(points=200))
        self.window.apply_config(c)
        self.window.accept_result(run_experiment(c))
        self.window.fields['mass'].setValue(2.)
        self.assertTrue(self.window.dirty)
        self.assertFalse(self.window.csv_button.isEnabled())
        self.assertFalse(self.window.png_button.isEnabled())
        self.assertFalse(self.window.play_button.isEnabled())

    def test_save_load_csv_and_png_through_native_actions(self):
        c = ExperimentConfig(model='ensemble', duration=1, count=100, notes='Prueba de investigación',
                             solver=SolverSettings(points=200))
        self.window.apply_config(c)
        self.window.accept_result(run_experiment(c))
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)/'proyecto.json'
            with patch('desktop.QFileDialog.getSaveFileName', return_value=(str(project), '')):
                self.window.save_project()
            loaded = ExperimentConfig.load(project)
            self.assertEqual(loaded.seed, c.seed)
            self.assertEqual(loaded.notes, c.notes)
            csv = Path(directory)/'datos.csv'
            with patch('desktop.QFileDialog.getSaveFileName', return_value=(str(csv), '')):
                self.window.export_csv()
            self.assertTrue(csv.exists())
            self.assertTrue(csv.with_suffix('.experiment.json').exists())
            png = Path(directory)/'escena.png'
            with patch('desktop.QFileDialog.getSaveFileName', return_value=(str(png), '')):
                self.window.export_png()
            self.assertGreater(png.stat().st_size, 1000)

    def test_loaded_precision_is_not_rounded_to_a_power_of_ten(self):
        c = ExperimentConfig(solver=SolverSettings(rtol=2.5e-9, atol=3.5e-14, points=200))
        self.window.apply_config(c)
        restored = self.window.collect_config()
        self.assertEqual(restored.solver.rtol, c.solver.rtol)
        self.assertEqual(restored.solver.atol, c.solver.atol)

    def test_particle_category_and_example_load_in_worker(self):
        self.window.family_selector.setCurrentIndex(self.window.family_selector.findData('Partículas y cuántica'))
        self.assertEqual(self.window.model_selector.count(),5)
        self.window.model_selector.setCurrentIndex(self.window.model_selector.findData('em_particle'))
        self.window.example_selector.setCurrentIndex(self.window.example_selector.findData('positron_helix'))
        QTest.mouseClick(self.window.load_example_button,Qt.MouseButton.LeftButton)
        self.wait_worker()
        self.assertIsNone(self.window.worker)
        self.assertEqual(self.window.result.config.parameters['species'],'positron')
        self.assertIn('Positrón',self.window.metadata_fields['project_name'].text())

    def test_auxiliary_dataset_export_and_research_metadata(self):
        c=ExperimentConfig(model='two_body',duration=1,project_name='Pión experimental',
                           researcher='Investigador',objective='Conservar el cuatro-momento',
                           references='PDG',solver=SolverSettings(points=200))
        self.window.apply_config(c);self.window.accept_result(run_experiment(c))
        self.assertEqual(self.window.data_panel.current_frame().shape[0],3)
        self.window.data_panel.selector.setCurrentText('Barrido angular')
        self.assertEqual(self.window.data_panel.current_frame().shape[0],200)
        with tempfile.TemporaryDirectory() as directory:
            csv=Path(directory)/'angular.csv'
            with patch('desktop.QFileDialog.getSaveFileName',return_value=(str(csv),'')):
                self.window.export_csv()
            self.assertIn('cos_theta_star',csv.read_text())
            restored=ExperimentConfig.load(csv.with_suffix('.experiment.json'))
            self.assertEqual(restored.researcher,c.researcher)
            self.assertEqual(restored.parameters,self.window.result.config.parameters)

    def test_tiny_time_units_and_fields_do_not_clip_on_loading(self):
        c=ExperimentConfig(model='radioactive',duration=1e-5,parameters={'half_life':1.5e-6},
                           solver=SolverSettings(points=200))
        self.window.apply_config(c);restored=self.window.collect_config()
        self.assertEqual(restored.duration,c.duration)
        self.assertEqual(restored.parameters['half_life'],c.parameters['half_life'])

    def test_nine_sections_and_compact_window_navigation(self):
        self.assertEqual(self.window.active_section,'inicio')
        expected={'inicio':7,'laboratorio':0,'simulador':0,'dinamicos':0,'geometria':0,'modelos':4,'particulas':5,'resultados':3,'cuaderno':6}
        self.assertEqual(len(self.window.nav_buttons),len(expected))
        self.window.resize(1000,720)
        for section,index in expected.items():
            self.window.nav_buttons[section].click();self.app.processEvents()
            self.assertEqual(self.window.tabs.currentIndex(),index)
            self.assertTrue(self.window.nav_buttons[section].isChecked())
        self.window.open_family('Partículas y cuántica')
        self.assertEqual(self.window.active_section,'modelos')
        self.assertEqual(self.window.library_family_selector.currentData(),'Partículas y cuántica')

    def test_dashboard_and_library_launch_examples(self):
        self.window.dashboard.exampleRequested.emit('electron_helix');self.wait_worker()
        self.assertEqual(self.window.active_section,'laboratorio')
        self.assertEqual(self.window.result.config.model,'em_particle')
        self.window.navigate_section('modelos')
        self.window.library_model_selector.setCurrentIndex(self.window.library_model_selector.findData('quantum_barrier'))
        self.window.library_example_selector.setCurrentIndex(self.window.library_example_selector.findData('quantum_top'))
        self.window.open_example(self.window.library_example_selector.currentData());self.wait_worker()
        self.assertEqual(self.window.result.config.parameters['energy'],5.)
        self.assertEqual(self.window.result.config.parameters['barrier'],5.)

    def test_particle_animation_and_playback_controls(self):
        c=ExperimentConfig(model='gas_box',duration=1,parameters={'bodies':12},solver=SolverSettings(points=200))
        self.window.apply_config(c);self.window.accept_result(run_experiment(c))
        self.assertEqual(self.window.active_section,'simulador')
        self.window.timeline.setValue(20);self.window.next_button.click()
        self.assertEqual(self.window.timeline.value(),21)
        self.window.previous_button.click();self.assertEqual(self.window.timeline.value(),20)
        shown=np.column_stack(self.window.scene.particle_artist._offsets3d)
        np.testing.assert_allclose(shown,self.window.result.extra['positions'][20])
        self.window.restart_button.click();self.assertEqual(self.window.timeline.value(),0)
        self.window.loop_check.setChecked(True);self.window.timeline.setValue(198)
        self.window._advance_frame();self.assertEqual(self.window.timeline.value(),0)
        self.window.navigate_section('dinamicos')
        self.assertEqual(self.window.model_selector.currentData(),'rossler')
        self.window.navigate_section('simulador')
        self.assertEqual(self.window.collect_config().parameters['bodies'],12)

    def test_mesh_visibility_graph_edges_labels_and_color_animation(self):
        c=ExperimentConfig(model='surface',duration=1,solver=SolverSettings(points=200))
        self.window.apply_config(c);self.window.accept_result(run_experiment(c))
        self.assertEqual(self.window.active_section,'geometria')
        self.assertEqual(len(self.window.scene.geometry_artists),2)
        self.window.geometry_check.setChecked(False)
        self.assertFalse(any(a.get_visible() for a in self.window.scene.geometry_artists))
        c=ExperimentConfig(model='graph_waves',duration=1,solver=SolverSettings(points=200))
        self.window.apply_config(c);self.window.accept_result(run_experiment(c))
        self.window.geometry_check.setChecked(True);self.window.labels_check.setChecked(True)
        self.window.timeline.setValue(100);self.window.scene.draw()
        scene=self.window.scene
        self.assertTrue(all(a.get_visible() for a in scene.node_labels))
        np.testing.assert_allclose(scene.particle_artist.get_array(),self.window.result.states[100,:32])
        expected=scene.particle_positions[100][scene.graph_edges]
        np.testing.assert_allclose(scene.edge_artist._segments3d,expected)
        self.assertEqual(len(scene.node_labels),32)

    def test_virtual_results_can_scroll_and_copy_beyond_first_thousand(self):
        r = run_experiment(ExperimentConfig(model='gas_box', duration=1,
                           parameters={'bodies': 12}, solver=SolverSettings(points=200)))
        self.window.accept_result(r)
        self.window.navigate_section('resultados')
        panel = self.window.data_panel
        panel.selector.setCurrentText('Trayectorias de partículas')
        table = panel.table
        self.assertEqual(table.model().rowCount(), 2400)
        last = table.model().index(2399, 2)
        table.scrollTo(last)
        table.setCurrentIndex(last)
        QTest.keyClick(table, Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(self.app.clipboard().text(), '12')
        self.assertEqual(table.model().index(2399, 0).data(), '199')
        panel.selector.setCurrentIndex(0)
        self.assertEqual(table.model().rowCount(), 200)

    def test_independent_window_owns_notes_workers_and_particle_engine(self):
        self.window.apply_config(ExperimentConfig(model='gas_box', duration=1,
                                 parameters={'bodies': 8}, solver=SolverSettings(points=200)))
        self.window.engine_selector.setCurrentIndex(self.window.engine_selector.findData('python'))
        self.window.notes.setPlainText('Original')
        self.window.run_simulation()
        clone = self.window.new_workspace()
        try:
            self.assertEqual(clone.notes.toPlainText(), 'Original')
            clone.notes.setPlainText('Copia')
            self.wait_worker()
            if clone.worker is not None:
                loop = QEventLoop()
                clone.worker.finished.connect(loop.quit)
                QTimer.singleShot(10000, loop.quit)
                loop.exec()
            self.assertEqual(clone.result.extra['engine'], 'python')
            self.assertIsNot(clone.result, self.window.result)
            self.assertEqual(self.window.notes.toPlainText(), 'Original')
            clone.dynamic_fields['bodies'].setValue(14)
            self.assertEqual(self.window.collect_config().parameters['bodies'], 8)
            self.assertTrue(clone.dirty)
            self.assertFalse(self.window.dirty)
        finally:
            clone.close()

    def test_neumorphic_slider_accepts_mouse_and_keyboard(self):
        self.window.navigate_section('laboratorio');self.app.processEvents()
        slider=self.window.timeline;slider.setRange(0,1000)
        QTest.mouseClick(slider,Qt.MouseButton.LeftButton,pos=QPoint(slider.width()-15,slider.height()//2))
        self.assertGreater(slider.value(),900)
        before=slider.value();QTest.keyClick(slider,Qt.Key.Key_Left)
        self.assertLess(slider.value(),before)


if __name__ == '__main__':
    unittest.main()
