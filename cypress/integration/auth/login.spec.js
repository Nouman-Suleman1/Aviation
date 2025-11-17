/// <reference types="cypress" />
import "..//..//support/commands";

context("Login", () => {
  it("Login as a test user with one profile should go to dashboard", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.url().should("include", "/identity/client/");

    cy.get(".admin-block h1").contains("Select an account");

    cy.get('.client-list').within(() => {
      cy.get('li').should('have.length.greaterThan', 1);
    });

     /// identity
     cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
     .should("have.attr", "href")
     .and("include", Cypress.env("sub_account"))
     .then((href) => {
       cy.visit(href);
     });

    cy.url().should("include", `/${Cypress.env("sub_account")}/dashboard/`);
  });

  it("Login failure", () => {
    cy.visit("/");

    cy.get("#id_email")
      .type(Cypress.env("email"), { delay: 30 })
      .should("have.value", "doug@brush.cc");

    cy.get("#id_password").type('random_password', { delay: 30 });

    cy.get("#login-button").click();

    cy.get('#error-messages ul li').first().contains('Incorrect email address or password.')
  });
});
