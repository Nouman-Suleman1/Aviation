import "../../support/commands";

context("Delete Overhead - Without Expenses", () => {
  before(() => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should('have.attr', 'href').and('include', `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      })

    cy.get("#primary-nav > div > a.overhead")
      .click();

    cy.get("#overhead-index > header > nav > a")
      .click();

    cy.get('input[name="title"]')
      .type("Overhead")

    cy.get('input[name="description"]')
      .type("Overhead description")

    cy.get(".actions .button")
      .click();
  });

  it("Should delete an overhead with no expense associated to it", () => {
    cy.get("#primary-nav > div > a.inbox")
      .click();

    cy.url()
      .should("include", `/${Cypress.env("sub_account")}/dashboard/`);

    cy.get('#primary-nav > div > a.overhead')
      .should('have.attr', 'href')
      .and('include', `/${Cypress.env("sub_account")}/overhead/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.get('.table-wrapper table tbody tr')
      .first().click();

    cy.url()
      .should("match", new RegExp(`/${Cypress.env("sub_account")}/overhead/\\d+`));

    cy.get(".actions .delete")
      .click();

    cy.get(".footer .button")
      .click();

    cy.url()
      .should("include", `/${Cypress.env("sub_account")}/overhead/`);

    cy.get('.table-wrapper h3')
      .should("have.text", "Your search returned no results.");
  });
});