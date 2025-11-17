context("ViewList", () => {
  it("Should show people list", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    /// identity
    cy.goToSubaccount(Cypress.env("sub_id"), Cypress.env("sub_account"), Cypress.env("username"));

    cy.showUsers(Cypress.env("sub_account"));

    // verify you see my profile, Administrators and Users headings display on the page
    cy.get(".headline").contains("My Profile");

    cy.get("#administrators").scrollIntoView();

    cy.get(".headline").contains("Administrators");

    cy.get("#pilots").scrollIntoView();

    cy.get(".headline").contains("Users");
  });
});
