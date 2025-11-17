context("SubmitExpense", () => {
    beforeEach(() => {
      cy.visit("/")

      cy.get("#id_email")
        .type(Cypress.env("email"), { delay: 30 });

      cy.get("#id_password")
        .type(Cypress.env("password"), { delay: 30 });

      cy.get("#login-button")
        .click();

      cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
        .should("have.attr", "href")
        .and("include", `${Cypress.env("sub_account")}`)
        .then((href) => {
          cy.visit(href);
        });

      cy.get("#primary-nav > div > a.expenses")
        .should("have.attr", "href")
        .and("include", `/${Cypress.env("sub_account")}/expenses/`)
        .then((href) => {
          cy.visit(href);
        });

      cy.get("a.button")
        .click();
    })

    let expenseInfo = {
      payee: "TESTING USER",
      total: 10,
      category: "Advertising",
      description: "description",
      quantity: 2,
      location: "USA",
      checkNumber: 1234
    }

  it("Should create an expense and then submit it", () => {
    cy.wait(2000);

    cy.get("#date-payee")
      .type(expenseInfo.payee);

    cy.get("#amount-location")
      .type(expenseInfo.total);

    cy.get('.account-payable select')
      .filter((index, selectElement) => {
        const options = Cypress.$(selectElement).find('option');
        const desiredOption = options.filter(':contains("Credit Card")').first();
        return desiredOption.length > 0;
      }).then(($selectElement) => {
        const desiredOption = $selectElement.find('option:contains("Credit Card")').first();
        const desiredValue = desiredOption.val();
        cy.wrap($selectElement).select(desiredValue);
      });

    cy.get('select[name="account"]')
      .eq(1).select(expenseInfo.category);

    cy.get('input[name="description"]')
      .type(expenseInfo.description);

    cy.get('input[name="charge_units"]')
      .type(expenseInfo.quantity);

    cy.get('input[name="location[title]"')
      .type(expenseInfo.location);

    cy.get("#expense-form-submit-bottom")
      .click();

    cy.contains("Submit")
      .click();

    cy.contains(`${expenseInfo.payee} - Submitted`).should("exist");
  });
});