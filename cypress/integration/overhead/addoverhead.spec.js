import "../../support/commands";

context("AddOverhead-AddOverhead", () => {
  it("Should Add Overhead", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`).click();

    cy.url().should("include", `/${Cypress.env("sub_account")}/dashboard/`)

    cy.get("#primary-nav > div > a.overhead")
      .click();

    cy.url()
      .should("include", `/${Cypress.env("sub_account")}/overhead/`);

    cy.get("#overhead-index > header > nav > a")
      .click();

    cy.get('input[name="title"]')
      .type("Overhead");

    cy.get('input[name="description"]')
      .type("Overhead description");

    cy.get(".actions .button")
      .click();

    cy.url()
      .should("match", new RegExp(`/${Cypress.env("sub_account")}/overhead/\\d+`));

    cy.get('.meta.table-wrapper table.meta tbody tr:nth-child(1) td')
      .should('contain.text', 'Overhead');
  });
});