class FakeDriverCause(Exception):  # noqa: N818
    def __init__(
        self,
        constraint_name: object = None,
        table_name: object = None,
    ) -> None:
        super().__init__("driver cause")
        self.constraint_name = constraint_name
        self.table_name = table_name


class FakeDriverError(Exception):
    def __init__(self, sqlstate: object = None) -> None:
        super().__init__("driver error")
        self.sqlstate = sqlstate
