context('DeleteCompanyAccount', () => {
	it('Should delete company account', () => {
    /// login
    cy.login(Cypress.env('email'), Cypress.env('password'));

    // select a subaccount
    cy.goToSubaccount(Cypress.env('sub_id'), Cypress.env('sub_account'), Cypress.env('username'));

    cy.showUsers(Cypress.env('sub_account'))

    cy.selectCompany();

    cy.get('.accounts-table > tbody > tr:nth-child(1) > td:nth-child(2) > div > input').invoke('val').then((account_name) => {
      //delete account
      cy.get('.accounts-table > tbody > tr:visible > td.action-icon > a').first().click()

      //verify account was deleted
      cy.get('.accounts-table').contains(account_name).should('not.exist')
    })
	});
});
