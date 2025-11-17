
context("CreateNewExpense", () => {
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
      .and("include", Cypress.env("sub_account"))
      .then((href) => {
        cy.visit(href);
      });

    cy.get("#primary-nav > div > a.expenses")
      .should("have.attr", "href")
      .and("include", "/awarnys-aviation/expenses/")
      .then((href) => {
        cy.visit(href);
      });

    cy.get("a.button")
      .click();

    cy.url()
      .should("include", "/awarnys-aviation/expenses/new/");
  })

  let expenseInfo = {
    payee: "TESTING USER",
    total: 10,
    category: "Aircraft",
    description: "description",
    quantity: 2,
    location: "USA",
    checkNumber: 1234
  }

  it("Should allow user to create a draft expense", () => {
    cy.wait(2000);

    cy.get("#date-payee")
      .type(expenseInfo.payee);

    cy.get("#amount-location")
      .type(expenseInfo.total);

    cy.get("#expense-form-draft-submit-bottom")
      .click();

    cy.url()
      .should('match', /\/awarnys-aviation\/expenses\/\d+/);
  });

  it("Should create a draft expense with line item", () => {
    cy.wait(2000)
    cy.get("#date-payee")
      .type(expenseInfo.payee);

    cy.get("#amount-location")
      .type(expenseInfo.total);

    cy.get('select[name="account"]')
      .eq(1).select(expenseInfo.category);

    cy.get('input[name="description"]')
      .type(expenseInfo.description);

    cy.get('input[name="charge_units"]')
      .type(expenseInfo.quantity);
      
    cy.get('input[name="currency[lineAmount]"')
      .type(expenseInfo.total);

    cy.get('input[name="location[title]"')
      .type(expenseInfo.location);

    cy.get("#expense-form-draft-submit-bottom")
      .click();

    cy.url()
      .should('match', /\/awarnys-aviation\/expenses\/\d+/);
  });

  it("Should create a draft expense paid with Awarnys Aviation credit card", () => {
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

    cy.get('input[name="currency[lineAmount]"')
      .type(expenseInfo.total);

    cy.get('input[name="location[title]"')
      .type(expenseInfo.location);

    cy.get("#expense-form-draft-submit-bottom")
      .click();

    cy.url()
      .should('match', /\/awarnys-aviation\/expenses\/\d+/);
    cy.contains('Paid from Awarnys Aviation > Credit Card ')
      .should('exist');

  });

  it("Should create a draft expense paid with Aviation Awarnys Bank Account", () => {
    cy.wait(2000);

    cy.get("#date-payee")
      .type(expenseInfo.payee);

    cy.get("#amount-location")
      .type(expenseInfo.total);

    cy.get('.account-payable select')
      .filter((index, selectElement) => {
        const options = Cypress.$(selectElement).find('option');
        const desiredOption = options.filter(':contains("Bank Account")').first();
        return desiredOption.length > 0;
      }).then(($selectElement) => {
        const desiredOption = $selectElement.find('option:contains("Bank Account")').first();
        const desiredValue = desiredOption.val();
        cy.wrap($selectElement).select(desiredValue);

      });
    cy.get(".check-number")
      .type(expenseInfo.checkNumber);

    cy.get('select[name="account"]')
      .eq(1).select(expenseInfo.category);

    cy.get('input[name="description"]')
      .type(expenseInfo.description);

    cy.get('input[name="charge_units"]')
      .type(expenseInfo.quantity);

    cy.get('input[name="currency[lineAmount]"')
      .type(expenseInfo.total);

    cy.get('input[name="location[title]"')
      .type(expenseInfo.location);

    cy.get("#expense-form-draft-submit-bottom")
      .click();

    cy.url()
      .should('match', /\/awarnys-aviation\/expenses\/\d+/);

    cy.contains('Paid from Awarnys Aviation > Bank Account')
      .should('exist');
      
    cy.contains(`(check #${expenseInfo.checkNumber})`)
      .should('exist')
  })
});