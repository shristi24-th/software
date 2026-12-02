"""GreenRoots Community Allotment Management System
Observer Pattern: Site Announcements and Notification Service
"""

from abc import ABC, abstractmethod
from typing import List, Optional
from datetime import datetime

from greenroots.core.models import Announcement
from greenroots.core.enums import AnnouncementCategory
from greenroots.repository.in_memory_repo import GreenRootsDataStore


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
        target_site_id = site_id.strip() if site_id and site_id.strip() else None
        if target_site_id is not None:
            self._store.sites.get_or_fail(target_site_id)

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

    def get_announcements_for_site(self, site_id: Optional[str]) -> List[Announcement]:
        return self._store.announcements.get_active_for_site(site_id)

    def get_all_announcements(self) -> List[Announcement]:
        return self._store.announcements.get_all()
