import "../../support/commands";

context("DeleteOverhead-WithExpenses", () => {
  before(() => {

    cy.login(Cypress.env("email"), Cypress.env("password"))

    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should("have.attr", "href").and("include", `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      });

    cy.get("#primary-nav > div > a.overhead")
      .click();

    cy.get("#overhead-index > header > nav > a")
      .click();

    cy.get('input[name="title"]')
      .type("Overhead");

    cy.get('input[name="description"]')
      .type("Overhead description")

    cy.get(".actions .button")
      .click();

    cy.get("#primary-nav > div > a.expenses")
      .click();

    cy.get("a.button")
      .click();

    cy.fixture("expense").then((expenseInfo) => {
      cy.get("#date-payee")
        .type(expenseInfo.payee);

      cy.get("#amount-location")
        .type(expenseInfo.total);

      cy.get(".add-association")
        .click();

      cy.get(".tabs .overhead")
        .click();

      cy.get(".tracked-list.overhead li")
        .first().click();

      cy.get("#expense-form-draft-submit-bottom")
        .click();
    });
  });

  it("Should not show the delete button with the overhead if it is associated with an exoense ", () => {
    cy.get("#primary-nav > div > a.inbox")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/dashboard/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.get("#primary-nav > div > a.overhead")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/overhead`)
      .then((href) => {
        cy.visit(href);
      });

    cy.get(".table-wrapper table tbody tr")
      .first().click();

    cy.url()
      .should("match", new RegExp(`/${Cypress.env("sub_account")}/overhead/\\d+`));

    cy.contains("Delete this overhead")
      .should("not.exist");

    cy.get('nav.actions')
      .contains('a', 'Delete this overhead').should('not.exist');
  });
});