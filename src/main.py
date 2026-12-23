import supervisely as sly
from supervisely import logger
from supervisely.api.app_api import WorkflowMeta, WorkflowSettings
from supervisely.tiny_timer import TinyTimer

import diff_task
import globals as g
from legacy_snapshot import use_restricted_snapshot_readers


def main():
    use_restricted_snapshot_readers()
    project_info = g.api.project.get_info_by_id(g.PROJECT_ID)
    if g.action == g.ActionType.DIFF:
        compare_versions(project_info)
        return
    if g.action == g.ActionType.CREATE:
        g.api.app.workflow.add_input_project(project_info, task_id=g.TASK_ID, meta=g.create_meta)
    else:
        g.api.app.workflow.add_input_project(
            project_info, task_id=g.TASK_ID, version_num=g.version_num, meta=g.restore_meta
        )
    timer = TinyTimer()
    if project_info.version:
        version_id = project_info.version.get("id")
        version_num = project_info.version.get("version")
    else:
        version_id, version_num = None, None
    if g.action == g.ActionType.CREATE:
        logger.info(f"Create new version for project: {project_info.name}")
        logger.info(f"Name: {g.version_name}, Description: {g.version_description}")
        logger.info(f"Enable preview: {g.enable_preview}")
        project_version_id = g.api.project.version.create(
            project_info=project_info,
            version_title=g.version_name,
            version_description=g.version_description,
            enable_preview=g.enable_preview,
        )
        if project_version_id is None:
            g.api.app.set_output_text(
                g.TASK_ID,
                f'New restore point was not created for "{project_info.name}"',
                description=f"See logs for details. Project ID: {project_info.id}",
                zmdi_icon="zmdi-close-circle",
                icon_color="#FFA500",
                background_color="#FFE8BE",
            )
        elif project_info.version and project_version_id == version_id:
            g.api.app.set_output_text(
                g.TASK_ID,
                f'New restore point was not created for "{project_info.name}"',
                description=f"No changes with the previous version {version_num}. Project ID: {project_info.id}",
                zmdi_icon="zmdi-close-circle",
                icon_color="#FFA500",
                background_color="#FFE8BE",
            )

        else:
            if version_num is None:
                version_num = 0

            meta = None
            if g.enable_preview:
                preview_project_info = g.api.project.version.get_info_by_id(
                    project_info.id, version_id=project_version_id
                )
                if preview_project_info.preview_project_id is not None:
                    meta = WorkflowMeta(
                        node_settings=WorkflowSettings(
                            url=f"/projects/{preview_project_info.preview_project_id}/datasets",
                            url_title="Open Preview",
                            description="With Enabled Preview",
                        )
                    )
            g.api.app.workflow.add_output_project(
                project_info,
                project_version_id,
                task_id=g.TASK_ID,
                meta=meta,
            )
            g.api.app.set_output_text(
                g.TASK_ID,
                f'New restore point created for "{project_info.name}"',
                description=f"Project ID: {project_info.id}, Version: {version_num + 1}",
                zmdi_icon="zmdi-time-restore",
            )
    elif g.action == g.ActionType.RESTORE:
        logger.info(f"Restore project: {project_info.name} from version: {g.version_num}")
        new_project_info = g.api.project.version.restore(project_info, version_id=g.version_id)
        if new_project_info is None:
            g.api.app.set_output_text(
                g.TASK_ID,
                f'Project "{project_info.name}" was not restored',
                description=f"Version number: {g.version_num}. See logs for details",
                zmdi_icon="zmdi-close-circle",
                icon_color="#FFA500",
                background_color="#FFE8BE",
            )
        else:
            g.api.app.workflow.add_output_project(new_project_info, task_id=g.TASK_ID)
            g.api.app.set_output_project(g.TASK_ID, new_project_info.id, new_project_info.name)
    elif g.action == g.ActionType.ENABLE_PREVIEW:
        logger.info(f"Enabling preview of version {g.version_num} for project {project_info.name}")
        new_project_info = g.api.project.version.enable_preview(
            project=project_info, version_id=g.version_id
        )
        logger.info(f"Preview enabled successfully. Preview project ID: {new_project_info.id}")
        g.api.app.workflow.add_output_project(
            project=project_info,
            version_id=g.version_id,
            task_id=g.TASK_ID,
            meta=WorkflowMeta(
                node_settings=WorkflowSettings(
                    title=f"Enable Version Preview",
                    url=f"/projects/{new_project_info.id}/datasets",
                    url_title="Open Preview",
                )
            ),
        )
        g.api.app.set_output_text(
            g.TASK_ID,
            f"Preview enabled for version number {g.version_num}",
            description=f"Project ID: {project_info.id}, Version ID: {g.version_id}",
            zmdi_icon="zmdi-eye",
        )
    elif g.action == g.ActionType.RESTORE_PREVIEW:
        version_info = g.api.project.version.get_info_by_id(
            project_info.id, version_id=g.version_id
        )
        preview_project_id = int(version_info.preview_project_id) if version_info.preview_project_id is not None else None
        version_workspace_id = g.api.project.version.get_or_create_versions_workspace(project_info.team_id)
        delete_later_name = project_info.name + "_delete_later"
        stale_project = g.api.project.get_info_by_name(
            version_workspace_id, delete_later_name, raise_error=False
        )
        if stale_project is not None:
            logger.warning(
                f"Found leftover project version preview '{delete_later_name}' (ID: {stale_project.id}). "
                f"Removing it before retrying."
            )
            g.api.project.remove_permanently(stale_project.id)

        if preview_project_id is None or (stale_project is not None and stale_project.id == preview_project_id):
            # No existing preview or the stale project was the preview itself — nothing to rename
            project_to_del_info = None
        else:
            project_to_del_info = g.api.project.edit_info(
                id=preview_project_id, name=delete_later_name
            )
        g.version_num = version_info.version
        logger.info(f"Restoring version {g.version_num} preview")
        new_project_info = g.api.project.version.enable_preview(
            project=project_info, version_id=g.version_id, overwrite=True
        )
        logger.info(f"Preview restored successfully. Preview project ID: {new_project_info.id}")
        g.api.app.workflow.add_output_project(
            project=project_info,
            version_id=g.version_id,
            task_id=g.TASK_ID,
            meta=WorkflowMeta(
                node_settings=WorkflowSettings(
                    title=f"Restore Version Preview",
                    url=f"/projects/{new_project_info.id}/datasets",
                    url_title="Open Preview",
                )
            ),
        )
        g.api.app.set_output_text(
            g.TASK_ID,
            f"Preview restored for version number {g.version_num}",
            description=f"Project ID: {project_info.id}, Version ID: {g.version_id}",
            zmdi_icon="zmdi-eye",
        )
        if project_to_del_info is not None:
            g.api.project.remove_permanently(project_to_del_info.id)
    diff = timer.get_sec()
    logger.debug(f"Project version {g.action} took {diff:.2f} sec")


def compare_versions(project_info):
    """Compare two versions of a project and publish the report to Team Files.

    The task itself carries the state: the panel finds this run through the task id
    recorded in the pair's `status.json`, so nothing here has to report to a registry.
    """
    logger.info(
        f"Comparing versions {g.version_id_from} and {g.version_id_to} "
        f"of project: {project_info.name}"
    )
    timer = TinyTimer()
    try:
        status = diff_task.run(
            g.api,
            project_info.id,
            g.version_id_from,
            g.version_id_to,
            task_id=g.TASK_ID,
        )
    except diff_task.DiffAlreadyRunning as busy:
        g.api.app.set_output_error(
            g.TASK_ID,
            "These versions are already being compared",
            description=str(busy),
        )
        return
    except Exception as error:
        g.api.app.set_output_error(
            g.TASK_ID,
            "Comparison failed",
            description=f"{error.__class__.__name__}: {error}",
            show_logs=True,
        )
        raise

    pair = f"v{status['versionFrom']} and v{status['versionTo']}"
    if status["status"] == diff_task.STATUS_UNSUPPORTED:
        g.api.app.set_output_error(
            g.TASK_ID,
            "These versions cannot be compared",
            description=status["message"],
        )
        return
    g.api.app.set_output_text(
        g.TASK_ID,
        f"Comparison of {pair} is ready",
        description=f"Project ID: {project_info.id}",
        zmdi_icon="zmdi-swap",
    )
    logger.debug(f"Project versions comparison took {timer.get_sec():.2f} sec")


if __name__ == "__main__":
    sly.main_wrapper("main", main)
