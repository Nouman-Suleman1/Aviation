context("AddNewClientActToExistUser", () => {
  it("Should allow a visitor to new act", () => {
    const userInfo = {
      firstName: "Fname",
      lastName: "Lname",
      email: "test@gmail.com",
      password: "test",
      company: "test group",
      shortName: "short-name",
    };

    cy.visit("/");

    cy.get("#id_email").type(Cypress.env("email"), { delay: 30 });

    cy.get("#id_password").type(Cypress.env("password"), { delay: 30 });

    cy.get("#login-button").click();

    cy.url().should("include", "/identity/client/");

    /// identity
    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should("have.attr", "href")
      .and("include", Cypress.env("sub_account"))
      .then((href) => {
        cy.visit(href);
      });

    cy.url().should("include", `/${Cypress.env("sub_account")}/dashboard/`);

    cy.get("#top-nav-right > span").click();
    cy.wait(1000);

    //click create acount
    cy.get("div.account-flyout > ul > li").contains("Add").click();

    cy.wait(1000);

    //input group name and user name
    var chars_for_name = "abcdefghijklmnopqrstuvwxyz";
    var random_text_group = "";
    var random_name = "";
    for (var ii = 0; ii < 15; ii++) {
      random_text_group +=
        chars_for_name[Math.floor(Math.random() * chars_for_name.length)];
      random_name +=
        chars_for_name[Math.floor(Math.random() * chars_for_name.length)];
    }

    cy.get("#id_name").type(random_text_group, { delay: 30 });
    cy.get("#id_slug").type(random_name, { delay: 30 });
    cy.get("#service_level-Private").click();

    cy.get("#sign-in > div > form > div.footer > input")
      .should("have.attr", "value", "Add Account")
      .click();

    cy.wait(3000);
  });
});
