from aviation.apps.financial import models as financial_models


DEFAULT_ACCOUNTS_PAYABLE_TITLE = 'Accounts Payable'
DEFAULT_ACCOUNTS_RECEIVABLE_TITLE = 'Accounts Receivable'

INITIAL_ACCOUNTS = [
    {'title': 'Bank Account',
     'account_type': financial_models.Account.BANK_TYPE},
    {'title': 'Credit Card',
     'account_type': financial_models.Account.CREDIT_CARD_TYPE},
]
