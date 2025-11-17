from aviation.apps.financial import models as financial_models


def displayable_accounts(company):
    # Return displayable accounts for `company`.
    return company.accounts.filter(
        account_type__in=[financial_models.Account.BANK_TYPE,
                          financial_models.Account.CREDIT_CARD_TYPE])
