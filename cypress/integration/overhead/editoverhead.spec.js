import "../../support/commands";

context("EditOverhead-EditOverhead", () => {
  before(() => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .click();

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

    cy.get("#primary-nav > div > a.inbox")
      .click()
  });

  it("Should allow to edit an overhead", () => {
    cy.url()
      .should("include", `/${Cypress.env("sub_account")}/dashboard/`);

    cy.get("#primary-nav > div > a.overhead")
      .should('have.attr', 'href').and('include', `${Cypress.env("sub_account")}/overhead/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.get("#overhead-table tbody tr:nth-child(1)")
      .click();

    cy.url()
      .should("match", new RegExp(`/${Cypress.env("sub_account")}/overhead/\\d+`));

    cy.get("nav.actions a.edit")
      .first().click();

    cy.url()
      .should("match", new RegExp(`/${Cypress.env("sub_account")}/overhead/\\d+/edit/`));

    cy.get('input[name="title"]')
      .type("s");

    cy.get(".actions .button")
      .click();

    cy.url()
      .should("match", new RegExp(`/${Cypress.env("sub_account")}/overhead/\\d+`));

    cy.get('.meta.table-wrapper table.meta tbody tr:nth-child(1) td')
      .contains("s");
  });
});