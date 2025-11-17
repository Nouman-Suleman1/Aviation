import "../../support/commands";

context("ViewOverhead-ViewList", () => {
  before(() => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should('have.attr', 'href').and('include', `${Cypress.env("sub_account")}`)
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
      .type("Overhead description");

    cy.get(".actions .button")
      .click();
  });

  it("Should display a list of overhead", () => {
    cy.get("#primary-nav > div > a.inbox")
      .should('have.attr', 'href').and('include', `${Cypress.env("sub_account")}/dashboard/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.get("#primary-nav > div > a.overhead")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/overhead/`)
      .then((href) => {
        cy.visit(href)
      });

    cy.get("#overhead-table tbody tr")
      .should("have.length.greaterThan", 0);
  });
});