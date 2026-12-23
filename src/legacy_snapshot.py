"""Exact globals used by legacy image project snapshots."""

# The writer serializes API info records and ProjectMeta. Figure geometry and
# metadata themselves are JSON; object classes store the SDK geometry types.
LEGACY_SNAPSHOT_GLOBALS = {
    "builtins": {"dict", "frozenset", "list", "set"},
    "collections": {"defaultdict", "deque", "OrderedDict"},
    "datetime": {"date", "datetime", "time", "timedelta", "timezone"},
    "supervisely.annotation.obj_class": {"ObjClass"},
    "supervisely.annotation.obj_class_collection": {"ObjClassCollection"},
    "supervisely.annotation.tag_meta": {"TagMeta"},
    "supervisely.annotation.tag_meta_collection": {"TagMetaCollection"},
    "supervisely.api.dataset_api": {"DatasetInfo"},
    "supervisely.api.entity_annotation.figure_api": {"FigureInfo"},
    "supervisely.api.image_api": {"ImageInfo", "AudioReference"},
    "supervisely.api.project_api": {"ProjectInfo"},
    "supervisely.geometry.alpha_mask": {"AlphaMask"},
    "supervisely.geometry.any_geometry": {"AnyGeometry"},
    "supervisely.geometry.bitmap": {"Bitmap"},
    "supervisely.geometry.closed_surface_mesh": {"ClosedSurfaceMesh"},
    "supervisely.geometry.cuboid": {"Cuboid"},
    "supervisely.geometry.cuboid_2d": {"Cuboid2d", "Cuboid2dTemplate"},
    "supervisely.geometry.cuboid_3d": {"Cuboid3d"},
    "supervisely.geometry.graph": {"GraphNodes", "KeypointsTemplate", "Node"},
    "supervisely.geometry.mask_3d": {"Mask3D"},
    "supervisely.geometry.mesh": {"Mesh"},
    "supervisely.geometry.multichannel_bitmap": {"MultichannelBitmap"},
    "supervisely.geometry.multipolygon": {"Multipolygon"},
    "supervisely.geometry.oriented_bbox": {"OrientedBBox"},
    "supervisely.geometry.point": {"Point"},
    "supervisely.geometry.point_3d": {"Point3d"},
    "supervisely.geometry.point_location": {"PointLocation"},
    "supervisely.geometry.pointcloud": {"Pointcloud"},
    "supervisely.geometry.polygon": {"Polygon"},
    "supervisely.geometry.polyline": {"Polyline"},
    "supervisely.geometry.polyline_3d": {"Polyline3D"},
    "supervisely.geometry.rectangle": {"Rectangle"},
    "supervisely.project.project_meta": {"ProjectMeta"},
    "supervisely.project.project_settings": {"LabelingInterface", "ProjectSettings"},
    "supervisely.project.project_type": {"ProjectType"},
}


def use_restricted_snapshot_readers():
    """Apply the snapshot policy to the app’s pinned SDK before opening a version."""
    from supervisely.project.project import CustomUnpickler
    from supervisely.project.versioning import container

    from safe_archive import extract_snapshot_tar

    CustomUnpickler._ALLOWED = LEGACY_SNAPSHOT_GLOBALS
    CustomUnpickler._ALLOWED_MODULE_PREFIXES = ()
    container._extractall = extract_snapshot_tar
