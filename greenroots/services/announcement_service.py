"""GreenRoots Community Allotment Management System
Observer Pattern: Site Announcements and Notification Service
"""

from abc import ABC, abstractmethod
from typing import Any, List, Optional
from datetime import datetime

from greenroots.core.exceptions import ValidationError
from greenroots.core.models import Announcement
from greenroots.core.enums import AnnouncementCategory
from greenroots.repository.in_memory_repo import GreenRootsDataStore

_UNSET = object()


class AnnouncementObserver(ABC):
    """Observer interface: Reacts to newly published announcements."""

    @abstractmethod
    def update(self, announcement: Announcement) -> None:
        pass


class AuditNotificationLogger(AnnouncementObserver):
    """Concrete Observer: Records broadcast events in an in-memory audit log."""

    def __init__(self):
        self.logs: List[str] = []

    def update(self, announcement: Announcement) -> None:
        target = f"Site #{announcement.site_id}" if announcement.site_id else "All Sites (Broadcast)"
        entry = (
            f"[{announcement.published_date}] [{announcement.category.value}] "
            f"Dispatched to {target}: '{announcement.title}' by {announcement.author}"
        )
        self.logs.append(entry)


class AnnouncementService:
    """Subject / Publisher overseeing announcement lifecycles and notifying registered observers."""

    def __init__(self, data_store: GreenRootsDataStore):
        self._store = data_store
        self._observers: List[AnnouncementObserver] = [AuditNotificationLogger()]

    def attach_observer(self, observer: AnnouncementObserver) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def detach_observer(self, observer: AnnouncementObserver) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def _notify(self, announcement: Announcement) -> None:
        for observer in self._observers:
            observer.update(announcement)

    def _resolve_site_id(self, site_id: Optional[str]) -> Optional[str]:
        target_site_id = site_id.strip() if site_id and site_id.strip() else None
        if target_site_id is not None:
            self._store.sites.get_or_fail(target_site_id)
        return target_site_id

    def publish_announcement(
        self,
        title: str,
        description: str,
        category: AnnouncementCategory,
        site_id: Optional[str] = None,
        author: str = "Site Management",
        is_urgent: bool = False,
    ) -> Announcement:
        """Creates, stores, and dispatches an announcement."""
        target_site_id = self._resolve_site_id(site_id)

        announcement = Announcement(
            announcement_id="",
            title=title,
            description=description,
            category=category,
            site_id=target_site_id,
            author=author,
            published_date=datetime.now().strftime("%Y-%m-%d %H:%M"),
            is_urgent=is_urgent,
        )
        self._store.announcements.add(announcement)
        self._notify(announcement)
        return announcement

    def update_announcement(
        self,
        announcement_id: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        category: Optional[AnnouncementCategory] = None,
        site_id: Any = _UNSET,
        is_urgent: Optional[bool] = None,
    ) -> Announcement:
        """Updates an existing notice and notifies subscribers of the revision."""
        ann = self._store.announcements.get_or_fail(announcement_id)
        if title is not None:
            if not title.strip():
                raise ValidationError("title", "Announcement title cannot be empty.")
            ann.title = title.strip()
        if description is not None:
            ann.description = description.strip()
        if category is not None:
            ann.category = (
                category if isinstance(category, AnnouncementCategory) else AnnouncementCategory(category)
            )
        if site_id is not _UNSET:
            ann.site_id = self._resolve_site_id(site_id)
        if is_urgent is not None:
            ann.is_urgent = bool(is_urgent)

        self._store.announcements.update(ann)
        self._notify(ann)
        return ann

    def remove_announcement(self, announcement_id: str) -> Announcement:
        """Deletes an announcement from the notice board."""
        ann = self._store.announcements.get_or_fail(announcement_id)
        self._store.announcements.delete(announcement_id)
        return ann

    def get_announcements_for_site(self, site_id: Optional[str]) -> List[Announcement]:
        return self._store.announcements.get_active_for_site(site_id)

    def get_all_announcements(self) -> List[Announcement]:
        return self._store.announcements.get_all()
