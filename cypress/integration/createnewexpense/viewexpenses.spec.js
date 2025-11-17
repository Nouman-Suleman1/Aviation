import "../../support/commands";

context("ViewExpenses-ClickInRecord", () => {
  it("Should allow user to view the expense and its details", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should("have.attr", "href")
      .and("include", Cypress.env("sub_account"))
      .then((href) => {
        cy.visit(href);
      });

    cy.url()
      .should('include', `/${Cypress.env("sub_account")}/dashboard/`);

    cy.get("#primary-nav > div > a.expenses")
      .should("have.attr", "href")
      .then((href) => {
        cy.visit(href);
      });

    cy.url()
      .should("include", `/${Cypress.env("sub_account")}/expenses/`)

    cy.get("a.button")
      .click();
  
    cy.fixture("expense").then((expenseInfo) => {

      cy.get("#date-payee")
        .type(expenseInfo.payee);

      cy.get("#amount-location")
        .type(expenseInfo.total);

      cy.get('.account-payable select')
        .filter((index, selectElement) => {
          const options = Cypress.$(selectElement).find('option');
          const desiredOption = options.filter(`:contains(${expenseInfo.paidWith})`).first();
          return desiredOption.length > 0;
        }).then(($selectElement) => {
          const desiredOption = $selectElement.find(`option:contains(${expenseInfo.paidWith})`).first();
          const desiredValue = desiredOption.val();
          cy.wrap($selectElement).select(desiredValue);
        });

      cy.get('select[name="account"]')
        .eq(1).select(`${expenseInfo.category}`);

      cy.get("#expense-form-draft-submit-bottom")
        .click()

      cy.url()
        .should('match', new RegExp(`/${Cypress.env("sub_account")}/expenses/\\d+`));
      
      cy.get("#expense h1")
        .should("contain.text", expenseInfo.payee)

      cy.get("#expense-amount")
        .should("have.text", "$" + `${expenseInfo.total}` + ".00")
    })
  })

  it("View Expenses - Admins Can See Own Expenses In Draft Status", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should("have.attr", "href")
      .and("include", Cypress.env("sub_account"))
      .then((href) => {
        cy.visit(href);
      });

    cy.url()
      .should('include', `/${Cypress.env("sub_account")}/dashboard/`);

    cy.get("#primary-nav > div > a.expenses")
      .should("have.attr", "href")
      .then((href) => {
        cy.visit(href);
      });

    cy.url()
      .should("include", `/${Cypress.env("sub_account")}/expenses/`)

    cy.get("a.button")
      .click();
    
    cy.fixture("expense").then((expenseInfo) => {
      cy.get("#date-payee")
        .type(expenseInfo.payee);

      cy.get("#amount-location")
        .type(expenseInfo.total);

      cy.get("#expense-form-draft-submit-bottom")
        .click()

      cy.url()
        .should('match', new RegExp(`/${Cypress.env("sub_account")}/expenses/\\d+`));

      cy.get("#primary-nav > div > a.inbox")
        .should("have.attr", "href")
        .then((href) => {
          cy.visit(href);
        });

      cy.get('#dashboard-expenses-table tbody tr')
        .should('have.length.gte', 1);

      cy.get('#dashboard-expenses-table tbody tr:first-child')
        .should('contain',expenseInfo.expensedBy);
    })
  })
})