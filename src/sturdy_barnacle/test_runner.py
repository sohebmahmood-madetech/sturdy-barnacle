"""Django test runner that runs the suite against a disposable PostgreSQL container."""

from django.conf import settings
from django.db import connections
from django.test.runner import DiscoverRunner

POSTGRES_IMAGE = "postgres:18-alpine"  # keep in step with compose.yaml


class TestcontainersRunner(DiscoverRunner):
    def setup_databases(self, **kwargs):
        # Imported lazily: testcontainers is a dev-only dependency.
        from testcontainers.community.postgres import PostgresContainer

        self._postgres = PostgresContainer(POSTGRES_IMAGE, driver=None)
        self._postgres.start()

        # settings.DATABASES["default"] is the same dict the connection handler
        # uses, so updating it in place repoints the (lazy) connection.
        connections["default"].close()
        settings.DATABASES["default"].update(
            NAME=self._postgres.dbname,
            USER=self._postgres.username,
            PASSWORD=self._postgres.password,
            HOST=self._postgres.get_container_host_ip(),
            PORT=str(self._postgres.get_exposed_port(5432)),
        )
        return super().setup_databases(**kwargs)

    def teardown_databases(self, old_config, **kwargs):
        try:
            super().teardown_databases(old_config, **kwargs)
        finally:
            self._postgres.stop()
