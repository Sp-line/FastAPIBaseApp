from typing import TYPE_CHECKING

from tests.fakes.schemas import AccountCreate

if TYPE_CHECKING:
    from tests.typedefs import AccountRepository


async def create_account(repository: AccountRepository, email: str) -> None:
    await repository.create(AccountCreate(email=email))
