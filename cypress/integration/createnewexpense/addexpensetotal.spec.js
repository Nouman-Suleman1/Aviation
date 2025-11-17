import "../../support/commands";

context("AddExenses-Total", () => {
  before(() => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should("have.attr", "href")
      .and("include", `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);

        cy.url().
          should('include', `/${Cypress.env("sub_account")}/dashboard/`);
      });
  })

  it("Should compare the total amount fields while creating an expense", () => {

    cy.get("#primary-nav > div > a.expenses")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/expenses/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.get("a.button")
      .click();

    cy.url()
      .should('include', `/${Cypress.env("sub_account")}/expenses/new/`);

    cy.fixture("expense").then((expenseInfo) => {
      cy.get("#date-payee")
        .type(expenseInfo.payee);

      cy.get("#amount-location")
        .type(expenseInfo.total);

      cy.get('.total > .total-amount')
        .should('contain.text', 'Amounts do not match.');

      cy.get('.amount-td .total-amount')
        .should('contain.text', 'Amounts do not match.');

      cy.get("body").click();

      cy.get('.total > .total-amount')
        .should('not.contain', 'Amounts do not match.');

      cy.get('.amount-td .total-amount')
        .should('not.contain', 'Amounts do not match.');

      cy.get('.total > .total-amount')
        .contains("$" + expenseInfo.total);

      cy.get('.amount-td .total-amount')
        .contains("$" + expenseInfo.total);
    });
  });
});