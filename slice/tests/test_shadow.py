"""The spacing rule measures shadows (contracts/plate-configuration.md, "The spacing rule:
shadows"): the outline and anchors shadow.py finds, held to the shadow built the slow way
(the union of every projected triangle), and the placement check that uses them, through
service.read_plate_configuration."""
import math

import numpy as np
import pytest
import shapely
import shapely.affinity
from hypothesis import given, settings
from hypothesis import strategies as st

from helpers import (CONTRACTS, FIXTURES, Parts, ball_stl, box_stl, cylinder_stl, l_prism_stl, mesh_stl, part_entry,
                     phase_2)
from penguin_slice import plate, service, shadow
from penguin_slice.mesh import _hull, read_binary_stl, read_mesh, read_triangles
from penguin_slice.service import PlateConfigurationRefused

PARTS = CONTRACTS / "examples" / "parts"
CORNER, RING, LEDGE, SPACER = ((PARTS / name).read_bytes() for name in ("corner.stl", "ring.stl", "ledge.stl",
                                                                        "spacer.stl"))
FRC = FIXTURES / "frc-parts"


def union_shadow(mesh, matrix):
    """The shadow by the contract's definition, built the slow way: the union of every
    projected triangle (one seen edge on as its segment)."""
    xy = (mesh.vertices @ np.asarray(matrix, dtype=np.float64).T)[:, :2]
    pieces = [shapely.Polygon(t) if abs(shadow._cross(t[0:1], t[1:2], t[2])[0]) > 1e-12 else
              shapely.LineString(t[[0, 1, 2]]).convex_hull for t in xy[mesh.faces]]
    return shapely.union_all(pieces)


def tilted(degrees_x, degrees_y):
    ax, ay = math.radians(degrees_x), math.radians(degrees_y)
    rx = ((1, 0, 0), (0, math.cos(ax), -math.sin(ax)), (0, math.sin(ax), math.cos(ax)))
    ry = ((math.cos(ay), 0, math.sin(ay)), (0, 1, 0), (-math.sin(ay), 0, math.cos(ay)))
    return [[sum(ry[i][k] * rx[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


SHAPES = {"box": box_stl(20, 30, 10), "l_prism": l_prism_stl(), "cylinder": cylinder_stl(), "ball": ball_stl(),
          "corner": CORNER, "ring": RING, "ledge": LEDGE, "pulley": (FRC / "pulley-v3.stl").read_bytes(),
          "inner_spacer": (FRC / "inner-spacer.stl").read_bytes()}
TURNS = {"up": plate.ORIENTATION_MATRICES["+z"], "on_its_side": plate.ORIENTATION_MATRICES["+x"],
         "tilted": tilted(25, -40)}


class TestTheOutline:
    @pytest.mark.parametrize("turn", sorted(TURNS))
    @pytest.mark.parametrize("name", sorted(SHAPES))
    def test_the_outline_holds_the_shadows_boundary_and_lies_in_the_shadow(self, name, turn):
        mesh = read_mesh(SHAPES[name])
        segments, anchors = shadow.outline(mesh, shadow.edge_table(mesh), TURNS[turn])
        union = union_shadow(mesh, TURNS[turn])
        lines = shapely.linestrings(segments)
        # Every segment and anchor lies in the shadow.
        assert shapely.distance(union, lines).max() < 1e-9
        assert shapely.distance(union, shapely.points(anchors)).max() < 1e-9
        # Every point of the shadow's boundary lies on a segment (GEOS's union leaves holes of
        # no area where triangles meet, which are not the shadow's).
        tree = shapely.STRtree(lines)
        for polygon in getattr(union, "geoms", [union]):
            if polygon.geom_type != "Polygon":          # a piece of triangles seen edge on
                rings = [polygon]
            else:
                rings = [polygon.exterior] + [r for r in polygon.interiors if shapely.Polygon(r).area > 1e-6]
            for ring in rings:
                corners = shapely.points(shapely.get_coordinates(ring))
                assert tree.query_nearest(corners, return_distance=True)[1].max() < 1e-9

    def test_a_box_seen_from_above_is_its_four_sides(self):
        mesh = read_mesh(box_stl(20, 30, 10))
        segments, anchors = shadow.outline(mesh, shadow.edge_table(mesh), TURNS["up"])
        assert sorted(map(tuple, segments.reshape(-1, 4).tolist())) == [
            (0.0, 0.0, 0.0, 30.0), (0.0, 0.0, 20.0, 0.0), (0.0, 30.0, 20.0, 30.0), (20.0, 0.0, 20.0, 30.0)]
        assert len(anchors) == 1

    def test_the_edges_inside_an_l_are_left_out(self):
        """The corner's top and bottom are fans of triangles: the edges between them lie inside
        the L and are not kept; its six sides are."""
        mesh = read_mesh(CORNER)
        segments, _ = shadow.outline(mesh, shadow.edge_table(mesh), TURNS["up"])
        assert len(segments) == 6

    def test_a_ring_has_an_anchor_on_each_of_its_two_outlines(self):
        mesh = read_mesh(RING)
        _, anchors = shadow.outline(mesh, shadow.edge_table(mesh), TURNS["up"])
        outer = shapely.box(*mesh.vertices[:, :2].min(axis=0), *mesh.vertices[:, :2].max(axis=0)).exterior
        assert len(anchors) == 2
        assert sorted(outer.distance(shapely.Point(a)) < 1e-9 for a in anchors) == [False, True]

    def test_a_triangle_seen_edge_on_counts_as_its_segment(self):
        """A square plate with a fin standing up from one edge, out beyond the square: an open
        surface, so the fin's projection, a segment, is part of the shadow."""
        vertices = [(0, 0, 0), (10, 0, 0), (10, 10, 0), (0, 10, 0), (10, 5, 0), (20, 5, 0), (20, 5, 8)]
        mesh = read_mesh(mesh_stl(vertices, [(0, 1, 2), (0, 2, 3), (4, 5, 6)]))
        segments, _ = shadow.outline(mesh, shadow.edge_table(mesh), TURNS["up"])
        assert ((10.0, 5.0), (20.0, 5.0)) in [tuple(map(tuple, s)) for s in segments.tolist()]

    def test_read_mesh_joins_the_corners_as_read_binary_stl_does(self):
        data = (FRC / "pulley-v3.stl").read_bytes()
        fast, checked = read_mesh(data, 25.4), read_binary_stl(data, "Pulley", scale=25.4)
        assert np.array_equal(fast.vertices, checked.vertices) and np.array_equal(fast.faces, checked.faces)
        assert fast.triangles == checked.triangles


class TestTriangles:
    """A triangle and two seen edge on (an open surface)."""
    STL = mesh_stl([(0, 0, 0), (10, 0, 0), (0, 10, 0), (20, 0, 0), (20, 0, 5), (20, 6, 9), (30, 0, 0), (40, 0, 0),
                    (50, 0, 3)], [(0, 1, 2), (3, 4, 5), (6, 7, 8)])

    @pytest.mark.parametrize("point, inside", [((1, 1), True), ((5, 5), True), ((0, 0), True), ((6, 6), False),
                                               ((-1, 1), False), ((20, 3), False), ((35, 0), False), ((35, 1), False),
                                               ((60, 60), False)])
    def test_a_point_in_a_triangle_or_on_its_edge(self, point, inside):
        """A triangle seen edge on holds no point: its edges are in the outline, which the
        rule measures first."""
        triangles = shadow.Triangles(read_triangles(self.STL), TURNS["up"])
        assert triangles.hold(np.array([point], dtype=float)).tolist() == [inside]

    @pytest.mark.parametrize("count", [1, shadow.DIRECT_POINTS + 1])
    def test_a_triangle_seen_from_below_holds_its_points_too(self, count):
        """An open surface whose one triangle runs clockwise seen from above."""
        below = read_triangles(mesh_stl([(0, 0, 0), (0, 10, 0), (10, 0, 0)], [(0, 1, 2)]))
        held = shadow.Triangles(below, TURNS["up"]).hold(np.tile([[2.0, 2.0], [8.0, 8.0]], (count, 1)))
        assert held.tolist() == [True, False] * count

    def test_each_point_is_answered_in_batches(self):
        """More points than one batch, every third inside: each gets its own answer."""
        points = np.array([(1.0, 1.0) if k % 3 == 0 else (6.0, 6.0) for k in range(2 * shadow.HOLD_BATCH + 5)])
        held = shadow.Triangles(read_triangles(self.STL), TURNS["up"]).hold(points)
        assert held.tolist() == [k % 3 == 0 for k in range(len(points))]

    def test_the_triangles_are_taken_about_a_centre(self):
        triangles = shadow.Triangles(read_triangles(self.STL), TURNS["up"], centre=(10.0, 10.0, 0.0))
        assert triangles.hold(np.array([[-9.0, -9.0], [1.0, 1.0]])).tolist() == [True, False]

    def test_no_points_or_no_triangles_with_an_inside(self):
        assert shadow.Triangles(read_triangles(self.STL), TURNS["up"]).hold(np.zeros((0, 2))).tolist() == []
        flat = read_triangles(mesh_stl([(0, 0, 0), (10, 0, 0), (10, 0, 9)], [(0, 1, 2)]))
        assert shadow.Triangles(flat, TURNS["up"]).hold(np.array([[5.0, 0.0]])).tolist() == [False]

    def test_unplaced_undoes_placed(self):
        points = np.array([[1.0, 2.0], [-3.0, 7.5]])
        move = (plate._cos_sin(37), (4.0, -2.0, 0.0), 120.0, 80.0)
        assert shadow.unplaced(shadow.placed(points, *move), *move) == pytest.approx(points, abs=1e-12)


def read(parts, instances, supports=False, store_parts=(("corner", "Corner", CORNER),)):
    """The plate configuration read against `parts` (helpers.Parts), its parts uploaded."""
    for _, _, data in store_parts:
        parts.add(data)
    data = phase_2({key: (name, stl) for key, name, stl in store_parts}, instances,
                   overrides={"enable_support": "1" if supports else "0"})
    return parts.read(data)


def corner(x, y, angle=0, ref="corner"):
    return {"ref": ref, "orientation": "+z", "angle": angle, "x": x, "y": y}


class TestTheRule:
    """The corner (contracts/examples/parts/corner.stl) is an L 60 mm square with arms 10 mm
    wide, centred on its footprint: the second corner moved by (s, s) lies s - 10 mm from the
    first's arms, its footprint inside the first's."""

    @pytest.mark.parametrize("step, accepted", [(15.01, True), (14.99, False), (25.0, True)])
    def test_nested_corners_pass_by_their_true_outlines(self, tmp_path, step, accepted):
        parts = Parts(tmp_path)
        instances = [corner(100, 120), corner(100 + step, 120 + step)]
        if accepted:
            assert len(read(parts, instances).instances) == 2
        else:
            report = pytest.raises(PlateConfigurationRefused, read, parts, instances).value
            assert report.where == {"part": "Corner", "instance": "Corner #1", "other_instance": "Corner #2"}
            assert report.message == "Corner #1 and Corner #2 are closer than 5 mm."

    def test_a_turned_corner_nested_from_the_other_side(self, tmp_path):
        """Turned 180 degrees, the second corner faces the first: their arms interlock."""
        parts = Parts(tmp_path)
        # The first's arms run along x = 70..130, y = 90..100 and x = 70..80, y = 90..150; the
        # second, turned, along x = 90..150 with y = 140..150 and x = 140..150: 40 mm apart.
        assert len(read(parts, [corner(100, 120), corner(120, 120, angle=180)]).instances) == 2

    @pytest.mark.parametrize("first_under", [True, False])
    def test_a_part_wholly_under_anothers_overhang_is_too_close(self, tmp_path, first_under):
        """A 4 mm box under the middle of the ledge's 20 mm shelf: its outline stays more than
        5 mm from the ledge's, but it lies inside the ledge's shadow, 0 mm from it. Found from
        either instance's side."""
        parts = Parts(tmp_path)
        small = box_stl(4, 4, 4)
        ledge_footprint = read_binary_stl(LEDGE, "Ledge")
        low, high = ledge_footprint.vertices.min(axis=0), ledge_footprint.vertices.max(axis=0)
        centre = (low + high) / 2
        # The shelf overhangs on the side of +x or -x: the 20 mm of the shadow the block does
        # not stand on.
        block = read_binary_stl(LEDGE, "Ledge").vertices
        foot = block[block[:, 2] <= low[2] + 1e-6][:, 0]
        shelf_x = (high[0] + foot.max()) / 2 if high[0] - foot.max() > 1 else (low[0] + foot.min()) / 2
        x = 170.0 + shelf_x - centre[0]
        instances = [{"ref": "box", "orientation": "+z", "angle": 0, "x": x, "y": 160.0}, corner(170, 160, ref="ledge")]
        if not first_under:
            instances.reverse()
        report = pytest.raises(PlateConfigurationRefused, read, parts, instances,
                               store_parts=(("ledge", "Ledge", LEDGE), ("box", "Box", small))).value
        assert report.error_code == "slice.placement_too_close"
        assert {report.where["instance"], report.where["other_instance"]} == {"Ledge #1", "Box #1"}

    @pytest.mark.parametrize("inside", [5.5, 5.02])
    @pytest.mark.parametrize("first_under", [True, False])
    def test_a_part_just_over_the_spacing_inside_anothers_overhang_is_too_close(self, tmp_path, first_under, inside):
        """The ledge (contracts/examples/parts/ledge.stl) is a block 20 mm long under x = 0..20
        with a shelf over x = 20..40, 30 mm wide, centred at (170, 160): its shelf covers x =
        170..190 on the plate, the block's wall at x = 170 and the shelf's end at x = 190 in its
        outline. A 4 mm box whose right side stands `inside` mm short of the shelf's end (5.5,
        or 5.02, just over the spacing, which holds the depth past which an anchor is asked to
        within 0.02 mm) has its outline apart from the ledge's and its every corner only that
        far inside the ledge's footprint: it lies in the ledge's shadow and is refused. The box
        is drawn far from its own origin, so that its anchors stand where the footprint's
        centre puts them only if that centre is taken off exactly."""
        parts = Parts(tmp_path)
        instances = [{"ref": "box", "orientation": "+z", "angle": 0, "x": 188.0 - inside, "y": 160.0},
                     corner(170, 160, ref="ledge")]
        if not first_under:
            instances.reverse()
        box = box_stl(4, 4, 4, origin=(60.0, 40.0, 0.0))
        report = pytest.raises(PlateConfigurationRefused, read, parts, instances,
                               store_parts=(("ledge", "Ledge", LEDGE), ("box", "Box", box))).value
        assert report.error_code == "slice.placement_too_close"
        assert {report.where["instance"], report.where["other_instance"]} == {"Ledge #1", "Box #1"}

    def test_a_part_just_past_a_footprints_open_side_is_measured_by_the_shadow(self, tmp_path):
        """A 4 mm box 2.1 mm past the side of the corner's footprint that spans its hollow
        (the line x + y = 230 for a corner centred at (100, 120)), the footprints apart but
        within 5 mm, the box 16.5 mm from the corner's arms: it passes."""
        parts = Parts(tmp_path)
        instances = [corner(100, 120), {"ref": "box", "orientation": "+z", "angle": 0, "x": 118.5, "y": 118.5}]
        assert len(read(parts, instances, store_parts=(("corner", "Corner", CORNER), ("box", "Box", box_stl(4, 4, 4))))
                   .instances) == 2

    def test_a_spacer_in_a_rings_hole_passes(self, tmp_path):
        parts = Parts(tmp_path)
        instances = [corner(170, 160, ref="ring"), corner(170, 160, ref="spacer")]
        # The hole is 60 by 50 mm, the spacer 40 by 30: 10 mm clear all round.
        assert len(read(parts, instances, store_parts=(("ring", "Ring", RING), ("spacer", "Spacer", SPACER)))
                   .instances) == 2

    @pytest.mark.parametrize("order", [(0, 1, 2), (0, 2, 1)])
    def test_the_pair_too_close_is_found_past_an_instances_first_partner(self, tmp_path, order):
        """Three instances. Spacer A (40 by 30 mm) at (150, 150); the corner B at (123, 128),
        whose footprint's open side comes 2.8 mm from A's lower left corner while its arms
        stay 27 mm away; spacer C at (193, 165), 3 mm to A's right. A's outline must be kept
        near each of its partners, not only near the first: A and C are refused, by name,
        whichever of B and C comes first in the plate."""
        a, b, c = (corner(150.0, 150.0, ref="spacer"), corner(123.0, 128.0, ref="corner"),
                   corner(193.0, 165.0, ref="spacer"))
        instances = [(a, b, c)[k] for k in order]
        parts, store_parts = Parts(tmp_path), (("spacer", "Spacer", SPACER), ("corner", "Corner", CORNER))
        report = pytest.raises(PlateConfigurationRefused, read, parts, instances, store_parts=store_parts).value
        assert report.error_code == "slice.placement_too_close"
        assert report.where == {"part": "Spacer", "instance": "Spacer #1", "other_instance": "Spacer #2"}
        # Without C the plate passes: A and B are apart by their shadows.
        assert len(read(parts, [a, b], store_parts=store_parts).instances) == 2

    def test_supports_ask_twelve_mm_between_shadows(self, tmp_path):
        parts = Parts(tmp_path)
        assert len(read(parts, [corner(100, 120), corner(122.01, 142.01)], supports=True).instances) == 2
        report = pytest.raises(PlateConfigurationRefused, read, parts, [corner(100, 120), corner(121.99, 141.99)],
                               supports=True).value
        assert report.message == ("Corner #1 and Corner #2 are closer than 12 mm, the room supports need between "
                                  "instances.")


class TestTheWork:
    def test_only_instances_whose_footprints_come_near_are_read(self, tmp_path, monkeypatch):
        """Instances far apart are decided by their footprints alone: no part file is read."""
        reads = []
        real = service.read_mesh
        monkeypatch.setattr(service, "read_mesh", lambda data, scale: reads.append(len(data)) or real(data, scale))
        parts = Parts(tmp_path)
        read(parts, [corner(50, 50), corner(200, 200)])
        assert reads == []
        read(parts, [corner(100, 120), corner(115.01, 135.01), corner(250, 250)])
        assert reads == [len(CORNER)]

    def test_each_part_is_read_once_for_its_rotations_and_its_shadows(self, tmp_path, monkeypatch):
        reads = []
        real = service.read_mesh
        monkeypatch.setattr(service, "read_mesh", lambda data, scale: reads.append(len(data)) or real(data, scale))
        parts = Parts(tmp_path)
        rotated = dict(corner(100, 120), rotation=[1.0, 0.0, 0.0, 0.0])
        del rotated["orientation"]
        read(parts, [rotated, corner(115.01, 135.01), corner(130.02, 150.02)])
        assert reads == [len(CORNER)]

    def test_only_the_outline_near_the_other_instances_is_kept(self, tmp_path, monkeypatch):
        """Two discs of a hundred sides, 4 mm apart: each instance keeps only the outline
        near the other, under half of its hundred sides."""
        parts = Parts(tmp_path)
        disc = cylinder_stl(10.0, 5.0, segments=100)
        parts.add(disc)
        data = phase_2({"disc": ("Disc", disc)}, [corner(100, 100, ref="disc"), corner(124, 100, ref="disc")])
        kept = {}
        real = plate.check_placement

        def spy(instances, placing, plate_, shadows=None):
            def recorded(regions):
                found = shadows(regions)
                kept.update({i: len(found.outline(i)) for i in regions})
                return found
            return real(instances, placing, plate_, shadows=recorded)
        monkeypatch.setattr(service, "check_placement", spy)
        assert pytest.raises(PlateConfigurationRefused, parts.read, data).value.error_code == \
            "slice.placement_too_close"
        assert set(kept) == {0, 1} and all(0 < count < 50 for count in kept.values())

    def test_a_part_gone_from_the_store_when_its_shadow_is_needed_is_missing(self, tmp_path):
        parts = Parts(tmp_path)
        parts.add(CORNER)
        parts.store.get(*next(iter(parts.store._entries))).path.unlink()
        data = phase_2({"corner": ("Corner", CORNER)}, [corner(100, 120), corner(115.01, 135.01)])
        report = pytest.raises(PlateConfigurationRefused, parts.read, data).value
        assert report.error_code == "slice.part_missing"
        assert report.where["missing_parts"] == [{"key": "corner", **{k: v for k, v in part_entry("Corner", CORNER)
                                                                      .items() if k != "name"}}]


class TestShortcuts:
    """The cheap answers before a pair is measured: each is exact when it answers."""

    @settings(derandomize=True, database=None, max_examples=60, deadline=None)
    @given(seed=st.integers(0, 2 ** 32 - 1))
    def test_an_end_of_each_in_one_square_is_within_the_spacing(self, seed):
        rng = np.random.default_rng(seed)
        a, b = rng.uniform(0, 40, (20, 2, 2)), rng.uniform(20, 60, (20, 2, 2))
        if not plate._cells(a, 5.0).isdisjoint(plate._cells(b, 5.0)):
            assert plate._segment_distances(a, b) <= 5.0

    @settings(derandomize=True, database=None, max_examples=300, deadline=None)
    @given(x=st.floats(-300, 300), y=st.floats(-300, 300), angle=st.floats(0, 2 * math.pi),
           apart=st.floats(5.0 * (1 + 1e-9), 12.0))
    def test_two_ends_more_than_the_spacing_apart_never_share_a_square(self, x, y, angle, apart):
        """The square's side is what makes the answer sure: two ends further apart than the
        spacing, by any amount up to 12 mm, never fall in one square."""
        p = np.array([[(x, y), (x, y)]])
        q = p + apart * np.array([math.cos(angle), math.sin(angle)])
        assert plate._cells(p, 5.0).isdisjoint(plate._cells(q, 5.0))

    def test_no_squares_far_off_any_plate_or_for_a_spacing_under_a_square(self):
        far = np.array([[(2e6, 0.0), (2e6, 1.0)]])
        assert plate._cells(far, 5.0) == set() and plate._cells(far / 1e6, 1.0) == set()

    @pytest.mark.parametrize("point, depth, inside", [((5, 5), 4.9, True), ((5, 5), 5.0, False), ((1, 5), 0.5, True),
                                                     ((1, 5), 1.0, False), ((11, 5), 0.0, False)])
    def test_a_point_deep_inside_a_footprint(self, point, depth, inside):
        square = [(0, 0), (10, 0), (10, 10), (0, 10), (0, 10)]          # a repeated corner is skipped
        assert plate._deep_inside(square, np.array([point], dtype=float), depth).tolist() == [inside]

    def test_nothing_is_deep_inside_a_footprint_of_no_area(self):
        assert plate._deep_inside([(0, 0), (10, 0), (0, 0)], np.array([[5.0, 0.0]]), -1.0).tolist() == [False]
        assert plate._deep_inside([(0, 0), (10, 0), (0, 10)], np.zeros((0, 2)), 1.0).tolist() == []

    def test_past_eight_boxes_one_box_round_them_all(self):
        segments = np.array([[(x, 0.0), (x + 1, 0.0)] for x in range(0, 100, 2)], dtype=float)
        boxes = [(x, -1.0, x + 0.5, 1.0) for x in range(0, 90, 10)]            # nine boxes
        assert len(shadow.near(segments, boxes[:8])) == 8
        assert len(shadow.near(segments, boxes)) == 41

    def test_nested_corners_never_read_their_triangles(self, tmp_path, monkeypatch):
        """The corners' anchors (each piece's rightmost corner) are never deep inside the
        other's footprint, so no triangles are read; the ledge's box is."""
        reads = []
        real = service._PartMeshes.triangles
        monkeypatch.setattr(service._PartMeshes, "triangles", lambda self, ref: reads.append(ref) or real(self, ref))
        read(Parts(tmp_path), [corner(100, 120), corner(115.01, 135.01), corner(130.02, 150.02)])
        assert reads == []

    def test_an_instance_far_off_the_plate_is_off_the_plate(self, tmp_path):
        parts = Parts(tmp_path)
        report = pytest.raises(PlateConfigurationRefused, read, parts, [corner(1e7, 1e7), corner(1e7 + 15.01,
                                                                                               1e7 + 15.01)]).value
        assert report.error_code == "slice.placement_off_plate"


class TestTheContainmentWork:
    """Which points the check asks of an instance's shadow (plate._close_pairs): only anchors
    deep inside its footprint, and of those in one square of side half the spacing, one.
    Two such anchors share their answer: one held lies more than the spacing inside the
    shadow, one not held more than the spacing from it, and the two are closer than that."""

    SQUARE = [(-50.0, -50.0), (50.0, -50.0), (50.0, 50.0), (-50.0, 50.0)]
    DOT = [(-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)]
    PARTS = {"big": {"name": "Big", "footprints": {"+z": {"hull": SQUARE, "height": 10.0}}},
             "dust": {"name": "Dust", "footprints": {"+z": {"hull": DOT, "height": 1.0}}}}
    PLATE = {"min": [0.0, 0.0], "max": [350.0, 320.0], "height": 300.0, "margin": 3.0, "spacing": 5.0}

    def shadows(self, instances, anchors, held_box, asked_log):
        """Shadows whose outlines are the footprints' sides and whose instance 0 holds the
        points inside `held_box` ((minx, miny, maxx, maxy)) only; `anchors` {i: (n, 2)}."""
        def factory(regions):
            def outline(i):
                hull = self.SQUARE if i == 0 else self.DOT
                points = np.asarray(hull) + (instances[i]["x"], instances[i]["y"])
                return np.stack([points, np.roll(points, -1, axis=0)], axis=1)

            def holds(asked, work):
                asked_log.append({i: len(points) for i, points in asked.items()})
                minx, miny, maxx, maxy = held_box
                return {i: (points[:, 0] >= minx) & (points[:, 0] <= maxx) & (points[:, 1] >= miny)
                        & (points[:, 1] <= maxy) for i, points in asked.items()}
            def anchors_of(i):          # the big part's anchor is a corner of its outline
                return anchors[i] if i in anchors else outline(i)[:1, 0]
            return plate.Shadows(outline, anchors_of, holds)
        return factory

    def test_many_anchors_in_few_squares_are_asked_once_each(self):
        """1,000 anchors in a 2 mm square deep inside the big part's footprint: at most four
        squares of 2.5 mm, so at most four points asked."""
        dust = 150.0 + np.random.default_rng(7).uniform(-1.0, 1.0, (1000, 2))
        instances = [{"ref": "big", "orientation": "+z", "angle": 0, "x": 150.0, "y": 150.0},
                     {"ref": "dust", "orientation": "+z", "angle": 0, "x": 150.0, "y": 150.0}]
        log = []
        problems = plate.check_placement(instances, self.PARTS, self.PLATE,
                                         shadows=self.shadows(instances, {1: dust}, (140.0, 140.0, 160.0, 160.0), log))
        assert [p["instances"] for p in problems] == [[0, 1]]
        assert len(log) == 1 and set(log[0]) == {0} and log[0][0] <= 4

    def test_an_anchor_near_the_footprints_side_is_not_asked(self):
        """Anchors within the spacing of the big footprint's side cannot lie more than the
        spacing inside its shadow: none is asked, and the pair passes."""
        near_side = np.array([[103.0, 150.0], [150.0, 197.0]])
        instances = [{"ref": "big", "orientation": "+z", "angle": 0, "x": 150.0, "y": 150.0},
                     {"ref": "dust", "orientation": "+z", "angle": 0, "x": 120.0, "y": 150.0}]
        log = []
        assert plate.check_placement(instances, self.PARTS, self.PLATE,
                                     shadows=self.shadows(instances, {1: near_side}, (0.0, 0.0, 300.0, 300.0), log)) == []
        assert log == []

    def test_each_answer_goes_to_the_instance_whose_anchor_it_was(self):
        """Two dust instances, one in the held box and one far from it: only the first pair
        is too close, though both are asked in one call."""
        instances = [{"ref": "big", "orientation": "+z", "angle": 0, "x": 150.0, "y": 150.0},
                     {"ref": "dust", "orientation": "+z", "angle": 0, "x": 130.0, "y": 130.0},
                     {"ref": "dust", "orientation": "+z", "angle": 0, "x": 170.0, "y": 170.0}]
        anchors = {1: np.array([[130.5, 130.5], [131.0, 131.0]]), 2: np.array([[170.0, 170.0]])}
        log = []
        problems = plate.check_placement(instances, self.PARTS, self.PLATE,
                                         shadows=self.shadows(instances, anchors, (120.0, 120.0, 140.0, 140.0), log))
        assert [p["instances"] for p in problems] == [[0, 1]]
        assert log == [{0: 2}]

    def test_every_anchor_gathered_and_square_handed_on_is_counted(self):
        """Two dusts of 1,000 anchors in the big square: each instance's anchors are
        gathered once (1,000 + 1,000 + 1), and each partner is handed one anchor a square
        (the dusts' squares to the big square, its one corner to each dust). Exactly that
        much placing work passes; one less is out of work."""
        rng = np.random.default_rng(11)
        anchors = {0: np.array([[100.0, 100.0]]), 1: 140.0 + rng.uniform(-1.0, 1.0, (1000, 2)),
                   2: 160.0 + rng.uniform(-1.0, 1.0, (1000, 2))}
        hulls = [[(100.0, 100.0), (200.0, 100.0), (200.0, 200.0), (100.0, 200.0)],
                 [(139.0, 139.0), (141.0, 139.0), (141.0, 141.0), (139.0, 141.0)],
                 [(159.0, 159.0), (161.0, 159.0), (161.0, 161.0), (159.0, 161.0)]]
        found = plate.Shadows(lambda i: np.zeros((0, 2, 2)), lambda i: anchors[i],
                              lambda asked, work: {i: np.zeros(len(p), dtype=bool) for i, p in asked.items()},
                              lambda i: (0, len(anchors[i])))
        squares = [len(plate._one_a_square(anchors[i], 2.5)[0]) for i in (0, 1, 2)]
        needed = 2001 + squares[1] + squares[2] + 2 * squares[0]
        apart = [(0, 1), (0, 2)]
        assert plate._contained(apart, found, hulls, 5.0, plate._Work(10 ** 6), plate._Work(needed)) == set()
        with pytest.raises(plate._OutOfWork):
            plate._contained(apart, found, hulls, 5.0, plate._Work(10 ** 6), plate._Work(needed - 1))

    def test_anchors_more_than_the_spacing_apart_are_asked_apart(self):
        """Two anchors 5.2 mm apart, one held and one not: a square of side half the spacing
        never holds both (one of 6 mm would)."""
        instances = [{"ref": "big", "orientation": "+z", "angle": 0, "x": 150.0, "y": 150.0},
                     {"ref": "dust", "orientation": "+z", "angle": 0, "x": 110.0, "y": 110.0},
                     {"ref": "dust", "orientation": "+z", "angle": 0, "x": 190.0, "y": 190.0}]
        anchors = {1: np.array([[120.5, 120.5]]), 2: np.array([[125.7, 120.5]])}
        log = []
        problems = plate.check_placement(instances, self.PARTS, self.PLATE,
                                         shadows=self.shadows(instances, anchors, (118.0, 118.0, 123.0, 123.0), log))
        assert [p["instances"] for p in problems] == [[0, 1]]
        assert log == [{0: 2}]


class TestTheWorkBound:
    """A check measures at most plate.WORK_PAIRS pairs (of segments whose boxes come within
    the spacing, or of a point and a triangle whose box holds it); past it, every pair not
    yet found apart is too close, as its footprints are."""

    @staticmethod
    def squares(*corners):
        return [[(x, y), (x + 10.0, y), (x + 10.0, y + 10.0), (x, y + 10.0)] for x, y in corners]

    def test_pairs_found_apart_before_the_work_runs_out_stay_apart(self):
        """Two pairs of squares, each 4 mm across and 4 mm up from the other (corners 5.66 mm
        apart), each pair's outlines 2 x 2 segments near: with work for 6, the first is
        measured and passes, the second is too close."""
        hulls = self.squares((0, 0), (14, 14), (100, 0), (114, 14))
        pairs = [(0, 1, False), (2, 3, False)]
        found = plate.hull_shadows(hulls)({})
        assert plate._close_pairs(pairs, found, hulls, 5.0, plate._Work(8)) == set()
        assert plate._close_pairs(pairs, found, hulls, 5.0, plate._Work(6)) == {(2, 3)}

    def test_a_pair_waiting_to_be_asked_inside_is_too_close_when_the_work_runs_out(self):
        """A small square in the middle of a large one: the outlines are apart, so one inside
        the other is asked, which the work left does not cover."""
        hulls = [[(0.0, 0.0), (100.0, 0.0), (100.0, 100.0), (0.0, 100.0)], self.squares((45, 45))[0]]
        pairs = plate._near_pairs([shapely.Polygon(h) for h in hulls], 5.0)
        assert pairs == [(0, 1, True)]
        hull_found = plate.hull_shadows(hulls)({})

        def holds(asked, work):            # the large square's shadow is a ring: it holds nothing
            work.take(sum(len(points) for points in asked.values()))
            return {i: np.zeros(len(points), dtype=bool) for i, points in asked.items()}
        found = plate.Shadows(hull_found.outline, hull_found.anchors, holds)
        assert plate._close_pairs(pairs, found, hulls, 5.0, plate._Work(1)) == set()
        assert plate._close_pairs(pairs, found, hulls, 5.0, plate._Work(0)) == {(0, 1)}

    def test_out_of_work_refuses_the_plate_naming_both_instances(self, tmp_path, monkeypatch):
        """Two corners turned 45 degrees, one 22 mm above the other (their arms 5.56 mm
        apart, slanting, so 24 pairs of segments are measured): they pass, and are refused
        when the check may measure fewer pairs than that."""
        parts = Parts(tmp_path)
        instances = [corner(100, 120, 45), corner(100, 142, 45)]
        assert len(read(parts, instances).instances) == 2
        monkeypatch.setattr(plate, "WORK_PAIRS", 24)
        assert len(read(parts, instances).instances) == 2
        monkeypatch.setattr(plate, "WORK_PAIRS", 23)
        report = pytest.raises(PlateConfigurationRefused, read, parts, instances).value
        assert report.error_code == "slice.placement_too_close"
        assert report.where == {"part": "Corner", "instance": "Corner #1", "other_instance": "Corner #2"}
        assert report.message == "Corner #1 and Corner #2 are closer than 5 mm."

    def test_past_the_outline_bound_every_near_pair_is_refused_by_its_footprints(self, tmp_path, monkeypatch):
        """The corner's outline is 6 segments. Two nested corners in one turn make one
        outline: they pass with a bound of 6 segments and are refused, by name, at 5. Laid by
        two rotations (the same turn written two ways), they make two outlines, 12 segments."""
        parts = Parts(tmp_path)
        instances = [corner(100, 120), corner(115.01, 135.01)]
        monkeypatch.setattr(plate, "OUTLINE_SEGMENTS", 6)
        assert len(read(parts, instances).instances) == 2
        monkeypatch.setattr(plate, "OUTLINE_SEGMENTS", 5)
        report = pytest.raises(PlateConfigurationRefused, read, parts, instances).value
        assert report.error_code == "slice.placement_too_close"
        assert report.where == {"part": "Corner", "instance": "Corner #1", "other_instance": "Corner #2"}
        assert report.message == "Corner #1 and Corner #2 are closer than 5 mm."
        turned = [dict(instances[0], rotation=[1.0, 0.0, 0.0, 0.0]), dict(instances[1], rotation=[-1.0, 0.0, 0.0, 0.0])]
        for instance in turned:
            del instance["orientation"]
        monkeypatch.setattr(plate, "OUTLINE_SEGMENTS", 12)
        assert len(read(parts, turned).instances) == 2
        monkeypatch.setattr(plate, "OUTLINE_SEGMENTS", 11)
        assert pytest.raises(PlateConfigurationRefused, read, parts, turned).value.error_code == \
            "slice.placement_too_close"

    def test_no_outline_is_made_past_the_outline_bound(self, tmp_path, monkeypatch):
        """Three nested corners in three turns: with a bound under one outline, the first
        outline made is the last, and nothing is held for the others."""
        made = []
        real = service.outline
        monkeypatch.setattr(service, "outline", lambda *args: made.append(1) or real(*args))
        monkeypatch.setattr(plate, "OUTLINE_SEGMENTS", 5)
        instances = [corner(100, 120), corner(115.01, 135.01), corner(130.02, 150.02)]
        for instance, rotation in zip(instances[1:], ([1.0, 0.0, 0.0, 0.0], [-1.0, 0.0, 0.0, 0.0])):
            del instance["orientation"]
            instance["rotation"] = rotation
        assert pytest.raises(PlateConfigurationRefused, read, Parts(tmp_path), instances).value.error_code == \
            "slice.placement_too_close"
        assert made == [1]

    @staticmethod
    def lattice(count=4):
        """`count` instances of a part made of three tetrahedra 1 mm across at the corners of
        a triangle 60 mm across, on a grid 7 mm square: every footprint overlaps every
        other, while the tetrahedra stay about 6 mm apart, so every pair is near, none
        shares a square, and no two segments come within the spacing (the review's hostile
        plate, small)."""
        base = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]], dtype=float)
        corners = np.array([[0, 0, 0], [60, 0, 0], [0, 60, 0]], dtype=float)
        vertices = (base[None] + corners[:, None]).reshape(-1, 3)
        faces = np.array([[0, 2, 1], [0, 1, 3], [1, 2, 3], [0, 3, 2]])[None] + 4 * np.arange(3)[:, None, None]
        data = mesh_stl(vertices, faces.reshape(-1, 3))
        instances = [corner(100.0 + 7.0 * (k % 2), 100.0 + 7.0 * (k // 2), ref="lattice") for k in range(count)]
        return instances, (("lattice", "Lattice", data),)

    def test_a_lattice_of_overlapping_footprints_passes_by_its_outlines(self, tmp_path):
        instances, store = self.lattice()
        assert len(read(Parts(tmp_path), instances, store_parts=store).instances) == 4

    def test_each_outline_placed_and_anchor_gathered_is_counted(self, tmp_path, monkeypatch):
        """Placing an outline for a pair costs its whole outline, and gathering its anchors
        each anchor, however few pairs of segments come near: the check stops at
        plate.PLACING_WORK and refuses the plate by name, having placed no more than the
        bound and one outline."""
        instances, store = self.lattice()
        placed_points = []
        real = service.placed
        monkeypatch.setattr(service, "placed", lambda points, *args: placed_points.append(len(points))
                            or real(points, *args))       # segments of an outline, or anchors
        parts = Parts(tmp_path)
        read(parts, instances, store_parts=store)
        needed = sum(placed_points)
        placed_points.clear()
        monkeypatch.setattr(plate, "PLACING_WORK", needed // 3, raising=False)
        report = pytest.raises(PlateConfigurationRefused, read, parts, instances, store_parts=store).value
        assert report.error_code == "slice.placement_too_close"
        assert report.where == {"part": "Lattice", "instance": "Lattice #1", "other_instance": "Lattice #2"}
        assert sum(placed_points) <= needed // 3 + max(placed_points)

    def test_each_instances_anchors_are_gathered_once(self, tmp_path, monkeypatch):
        """However many partners an instance has, its anchors are placed once in a check."""
        instances, store = self.lattice()
        gathered = []
        real = plate._close_pairs

        def counting(pairs, found, *args, **kwargs):
            anchors = found.anchors
            found.anchors = lambda i: gathered.append(i) or anchors(i)
            return real(pairs, found, *args, **kwargs)
        monkeypatch.setattr(plate, "_close_pairs", counting)
        read(Parts(tmp_path), instances, store_parts=store)
        assert sorted(gathered) == [0, 1, 2, 3]

    @pytest.mark.parametrize("count", [1, shadow.DIRECT_POINTS + 1])
    def test_a_point_under_a_triangles_box_is_counted(self, count):
        """By looking at every box (a few points) and through the index (more)."""
        triangles = shadow.Triangles(read_triangles(TestTriangles.STL), TURNS["up"])
        outside = np.full((count, 2), 60.0)
        assert triangles.hold(outside, plate._Work(0)).tolist() == [False] * count
        with pytest.raises(plate._OutOfWork):
            triangles.hold(np.full((count, 2), 6.0), plate._Work(count - 1))
        work = plate._Work(count)
        assert triangles.hold(np.full((count, 2), 6.0), work).tolist() == [False] * count and work.left == 0

    def test_each_way_of_measuring_outlines_counts_its_pairs(self):
        """Through the index (two diagonal rows of 1,000 short segments 5.30 mm apart, 26,563
        pairs of boxes within 5 mm, the first batch alone over 1,000), and directly (ten
        segments 4.6 mm from six: 36 pairs; segments far apart count none)."""
        start = np.repeat(np.arange(1000, dtype=float)[:, None] * 0.1, 2, axis=1)
        a = np.stack([start, start + 0.1], axis=1)
        work = plate._Work(10 ** 6)
        assert plate._outlines_within(a, a + np.array([0.0, 7.5]), 5.0, work=work) is False
        assert 10 ** 6 - work.left == 26_563
        with pytest.raises(plate._OutOfWork):
            plate._outlines_within(a, a + np.array([0.0, 7.5]), 5.0, work=plate._Work(1000))
        work = plate._Work(36)
        assert plate._outlines_within(a[:10], a[:10] + np.array([0.0, 5.5]), 5.0, work=work) is True
        assert work.left == 0
        with pytest.raises(plate._OutOfWork):
            plate._outlines_within(a[:10], a[:10] + np.array([0.0, 5.5]), 5.0, work=plate._Work(35))
        assert plate._outlines_within(a[:10], a[:10] + np.array([20.0, 0.0]), 5.0, work=plate._Work(0)) is False


class TestOutlinesWithin:
    """Two outlines are within a distance by every pair of segments compared, or through the
    spatial index for many: both give GEOS's own distance's answer."""

    @settings(derandomize=True, database=None, max_examples=40, deadline=None)
    @given(seed=st.integers(0, 2 ** 32 - 1), limit=st.floats(0.0, 8.0))
    def test_both_ways_agree_with_geos(self, seed, limit):
        rng = np.random.default_rng(seed)
        a = rng.uniform(0, 60, (30, 2, 2))
        b = rng.uniform(40, 100, (30, 2, 2))
        exact = shapely.distance(shapely.multilinestrings(list(a)), shapely.multilinestrings(list(b)))
        if abs(exact - limit) < 1e-9:
            return
        assert plate._segment_distances(a, b) == pytest.approx(exact, abs=1e-9)
        direct = plate._outlines_within(a, b, limit)
        indexed = plate._outlines_within(a, b, limit, direct_pairs=0)
        assert direct == indexed == (exact <= limit)

    @pytest.mark.parametrize("rise, within", [(7.5, False), (6.5, True)])
    def test_through_the_index_in_batches(self, rise, within):
        """Two diagonal rows of 1,000 short segments, the second `rise` mm above the first
        (5.30 and 4.60 mm from it), their bounding boxes overlapping: the index is asked in
        batches of INDEX_BATCH, to the last batch when none is within."""
        start = np.repeat(np.arange(1000, dtype=float)[:, None] * 0.1, 2, axis=1)
        a = np.stack([start, start + 0.1], axis=1)
        b = a + np.array([0.0, rise])
        assert len(b) > plate.INDEX_BATCH
        assert plate._outlines_within(a, b, 5.0) is within

    def test_crossing_and_touching_segments_are_0_apart(self):
        cross = np.array([[(0.0, 0.0), (10.0, 10.0)]]), np.array([[(0.0, 10.0), (10.0, 0.0)]])
        touch = np.array([[(0.0, 0.0), (10.0, 0.0)]]), np.array([[(10.0, 0.0), (10.0, 5.0)]])
        assert plate._segment_distances(*cross) == 0.0 and plate._segment_distances(*touch) == 0.0
        assert plate._outlines_within(np.zeros((0, 2, 2)), touch[1], 1.0) is False


class TestAgainstTheDefinition:
    """Two corners at any angles and places: the check refuses them exactly when their
    shadows, built the slow way, are closer than 5 mm (away from the band of 0.005 mm round
    the figure where the contract lets two checks differ)."""

    @settings(derandomize=True, database=None, max_examples=60, deadline=None)
    @given(angle=st.integers(0, 359), other=st.integers(0, 359), dx=st.floats(-70, 70), dy=st.floats(-70, 70))
    def test_the_check_agrees_with_the_union_of_triangles(self, tmp_path_factory, angle, other, dx, dy):
        mesh = read_mesh(CORNER)
        offset = (mesh.vertices.min(axis=0) + mesh.vertices.max(axis=0)) / 2
        first = shapely.affinity.translate(shapely.affinity.rotate(
            shapely.affinity.translate(union_shadow(mesh, TURNS["up"]), -offset[0], -offset[1]), angle,
            origin=(0, 0)), 170, 160)
        second = shapely.affinity.translate(shapely.affinity.rotate(
            shapely.affinity.translate(union_shadow(mesh, TURNS["up"]), -offset[0], -offset[1]), other,
            origin=(0, 0)), 170 + dx, 160 + dy)
        distance = first.distance(second)
        if abs(distance - plate.SPACING_MM) < 0.005:
            return
        parts = Parts(tmp_path_factory.mktemp("plate"))
        instances = [corner(170, 160, angle), corner(170 + dx, 160 + dy, other)]
        try:
            read(parts, instances)
            refused = False
        except PlateConfigurationRefused as exc:
            assert exc.error_code == "slice.placement_too_close"
            refused = True
        assert refused == (distance < plate.SPACING_MM), distance
