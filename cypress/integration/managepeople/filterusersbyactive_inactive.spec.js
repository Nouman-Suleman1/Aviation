/// <reference types="cypress" />

context("FilterUsersByActive/Inactive", () => {
  it("Should filter users by Active or Inactive", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    /// identity
    cy.goToSubaccount(Cypress.env("sub_id"), Cypress.env("sub_account"), Cypress.env("username"));

    /// filters inactive users
    cy.filterUsers(Cypress.env("sub_account"), Cypress.env("inactive"));

    cy.get("section#pilots > div > .user-accounts > li:visible").each(($el) => {
      cy.wrap($el).should("have.class", "inactive");
    });
    /// select 'Show Active'
    cy.selectUsers(Cypress.env("active"));

    cy.get("section#pilots > div > .user-accounts > li:visible").each(($el) => {
      cy.wrap($el).should("have.class", "active");
    });
  });
});
