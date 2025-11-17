import "../../support/commands";

context("ViewOvherhead - ViewOverheadDetails", () => {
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
      .click();
  })

  it("Should allow to view overhead details", () => {
    let overheadDetails = {}
    cy.url()
      .should("include", `/${Cypress.env("sub_account")}/dashboard/`);

    cy.get("#primary-nav > div > a.overhead")
      .should('have.attr', 'href').and('include', `${Cypress.env("sub_account")}/overhead/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.get("#overhead-table tbody tr:nth-child(1)")
      .find(" td")
      .then((overHead) => {
        overheadDetails = overHead.map((index, element) => {
          return Cypress.$(element).text().trim()
        });
        cy.get("#overhead-table tbody tr:nth-child(1)")
          .click();

        cy.get('.meta.table-wrapper table.meta tbody tr:nth-child(1) td')
          .should("have.text", overheadDetails[0]);

        cy.get('.meta.table-wrapper table.meta tbody tr:nth-child(2) td')
          .should("have.text", overheadDetails[1]);
      });
  });
});