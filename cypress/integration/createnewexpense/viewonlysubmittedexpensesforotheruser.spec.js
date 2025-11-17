context("View Expenses - when you are admin", () => {
  const { email, password, sub_id, sub_account, username } = Cypress.env();
  const columnIndex = 2;

  const checkExpenses = (assertionCallback) => {
    cy.login(email, password);
    cy.goToSubaccount(sub_id, sub_account, username);
    cy.get('div.pagination-nav > a').each((link, index) => {
      cy.visit(`/${sub_account}/dashboard/?page=${index + 1}`);
      cy.get('#dashboard-expenses-table tbody tr').each((row) => {
        cy.wrap(row).find(`td:first-child`).invoke('text').then((text) => {
            assertionCallback(row, text);
        });
      });
    });
  };

  it("Should not see other user's draft expenses", () => {
    checkExpenses((row, text) => {
      if(text === 'Draft')
        cy.wrap(row).find(`td:eq(${columnIndex})`).should('have.text', username);
    });
  });

  it("Should see other user's submitted expenses", () => {
    checkExpenses((row, text) => {
      if(text !== 'Draft')
        cy.wrap(row).find(`td:eq(${columnIndex})`).should('not.have.text', username);
    });
  });
});
