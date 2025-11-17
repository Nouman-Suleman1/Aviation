context('Inactive User Click Invite Click', () => {
  it('Login Fails, redirects to account disabled page', () => {
    cy.visit(Cypress.env('claim_link'));

    cy.url().should('include', `/${Cypress.env('sub_account')}/account-disabled/`);

    cy.get('.admin-block h1').contains('Account disabled');
});
});
