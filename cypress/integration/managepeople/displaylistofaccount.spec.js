/// <reference types="cypress" />
import "../../support/commands";

context("SelectAccount", () => {
  it("Display list of accounts to select", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    // display list of accounts
    cy.get(".admin-block h1").contains("Select an account");
    cy.get('.client-list').within(() => {
      cy.get('li').should('have.length.greaterThan', 1);
    });

    // select a subaccount
    cy.goToSubaccount(Cypress.env("sub_id"), Cypress.env("sub_account"), Cypress.env("username"));
  });

  it("Allow user to switch to different account", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    // select a subaccount
    cy.goToSubaccount(Cypress.env("sub_id"), Cypress.env("sub_account"), Cypress.env("username"));

    cy.get("span.js-user-name").click();

    cy.get("div.account-flyout > ul li")
      .first()
      .invoke('text')
      .then((text) => {
        cy.get("div.account-flyout > ul li").first().click();
        cy.wait(1000);
        cy.get("span.js-user-name").first().should("contain", text.trim());
      });
  });
});
