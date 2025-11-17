import faker from 'faker';

context("AddNewClientActToExistUser", () => {
  it("Should allow a visitor to new act", () => {

    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.goToSubaccount(Cypress.env("sub_id"), Cypress.env("sub_account"), Cypress.env("username"));

    cy.get("#top-nav-right > span").click();
    cy.wait(1000);

    //click create acount
    cy.get("div.account-flyout > ul > li")
      .contains("Add")
      .click({ force: true });

    cy.wait(1000);

    let random_text_group = faker.company.companyName();
    let random_name = faker.name.firstName();

    cy.get("#id_name").type(random_text_group, { delay: 30 });
    cy.get("#id_slug").type(random_name, { delay: 30 });
    cy.get("#service_level-Corporate").click();

    cy.get("#sign-in > div > form > div.footer > input")
      .should("have.attr", "value", "Add Account")
      .click();

    cy.get("a.button")
      .should("have.attr", "href")
      .and("include", "dashboard")
      .then((href) => {
        cy.visit(href);
      });
    cy.get("span.user-name").should("contain.text", random_text_group);
  });
});
