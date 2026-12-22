"""Error shared by the ports that store data."""


class StorageUnavailableError(Exception):
    """The data could not be read or saved. A change may have been applied."""
