import unittest

import numpy as np

from model import Model


class DispBeamColumnTests(unittest.TestCase):
    def make_vertical_elastic_beam(self):
        model = Model()
        model.node(1, 0.0, 0.0)
        model.node(2, 0.0, 1.0)
        model.section("elasticSection", "sec", 1.0, 10.0, 1.0)
        model.beamIntegration("lobatto", "int", 5, "sec")
        model.geomTransf("linear", "lin")
        beam = model.element("dispBeamColumn", "ele", 1, 2, "lin", "int")
        return model, beam

    def test_elastic_beam_global_stiffness_for_vertical_member(self):
        _, beam = self.make_vertical_elastic_beam()

        np.testing.assert_allclose(
            beam.getElementStiffness(),
            np.array(
                [
                    [12.0, 0.0, -6.0, -12.0, 0.0, -6.0],
                    [0.0, 10.0, 0.0, 0.0, -10.0, 0.0],
                    [-6.0, 0.0, 4.0, 6.0, 0.0, 2.0],
                    [-12.0, 0.0, 6.0, 12.0, 0.0, 6.0],
                    [0.0, -10.0, 0.0, 0.0, 10.0, 0.0],
                    [-6.0, 0.0, 2.0, 6.0, 0.0, 4.0],
                ]
            ),
            atol=1e-12,
        )

    def test_elastic_beam_forces_match_stiffness_times_displacement(self):
        model, beam = self.make_vertical_elastic_beam()
        displacement = np.array([[0.0, 1.0, 0.0, 0.0, 0.0, 0.0]]).T

        model.getNode(1).state.disp = displacement[0:3].copy()
        model.getNode(2).state.disp = displacement[3:6].copy()
        beam.setElementDeformations()

        np.testing.assert_allclose(
            beam.getElementForces(),
            beam.getElementStiffness() @ displacement,
            atol=1e-12,
        )


class DispBeamColumnStateTests(unittest.TestCase):
    '''commit/revert propagation Domain -> Element -> Section -> Material'''

    def make_vertical_steel_beam(self):
        model = Model()
        model.node(1, 0.0, 0.0)
        model.node(2, 0.0, 1.0)
        model.material("steel01", "axial", 1.0, 100.0, 0.01)  # epsy = 0.01
        model.material("elastic", "bending", 1.0)
        model.section("aggregator", "sec", "axial", "bending")
        model.beamIntegration("lobatto", "int", 3, "sec")
        model.geomTransf("linear", "lin")
        beam = model.element("dispBeamColumn", "ele", 1, 2, "lin", "int")
        return model, beam

    def impose_axial_displacement(self, model, beam, uy: float):
        # vertical member: global Uy of node 2 is the local axial elongation
        model.getNode(2).state.disp = np.array([[0.0], [uy], [0.0]])
        beam.setElementDeformations()

    def axial_force(self, beam) -> float:
        return float(beam.getElementForces()[4, 0])

    def test_commit_keeps_plastic_history(self):
        model, beam = self.make_vertical_steel_beam()

        self.impose_axial_displacement(model, beam, 0.05)  # 5 x yield strain
        model.commit()
        self.impose_axial_displacement(model, beam, 0.0)   # unload to zero

        # after yielding and unloading the material keeps a residual stress
        self.assertLess(self.axial_force(beam), -1e-6)
        for section in beam.sections:
            self.assertAlmostEqual(section.axialMaterial.state.strainP, 0.05)

    def test_revert_discards_trial_state(self):
        model, beam = self.make_vertical_steel_beam()

        self.impose_axial_displacement(model, beam, 0.05)
        model.revert()

        for section in beam.sections:
            self.assertEqual(section.axialMaterial.state.strain, 0.0)
            self.assertEqual(section.axialMaterial.state.stress, 0.0)
        np.testing.assert_allclose(model.getNode(2).getDisp(), np.zeros((3, 1)))

        # without commit the yielding step leaves no trace
        self.impose_axial_displacement(model, beam, 0.0)
        self.assertAlmostEqual(self.axial_force(beam), 0.0)

    def test_elastic_section_commit_and_revert(self):
        model = Model()
        model.node(1, 0.0, 0.0)
        model.node(2, 1.0, 0.0)
        model.section("elasticSection", "sec", 1.0, 10.0, 1.0)
        model.beamIntegration("lobatto", "int", 3, "sec")
        model.geomTransf("linear", "lin")
        beam = model.element("dispBeamColumn", "ele", 1, 2, "lin", "int")

        model.getNode(2).state.disp = np.array([[0.1], [0.0], [0.0]])
        beam.setElementDeformations()
        model.commit()
        committed = beam.getElementForces().copy()

        model.getNode(2).state.disp = np.array([[0.5], [0.0], [0.0]])
        beam.setElementDeformations()
        model.revert()

        np.testing.assert_allclose(beam.getElementForces(), committed, atol=1e-12)


if __name__ == "__main__":
    unittest.main()
