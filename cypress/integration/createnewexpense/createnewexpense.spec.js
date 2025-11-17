import "../../support/commands";

context("AddExpenses-AddNewExpense", () => {
  before(() => {
    cy.visit("/")

    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should('have.attr', 'href').and('include', `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      })

    cy.url().should('include', `/${Cypress.env("sub_account")}/dashboard/`);

    cy.get('#primary-nav > div > a.aircraft')
    .should('have.attr', 'href')
    .and('include', `/${Cypress.env("sub_account")}/track/aircraft/`)
    .then((href) => {
      cy.visit(href);
    });

    cy.createAircraft();

    cy.get("#primary-nav > div > a.trips")
    .should("have.attr", "href")
    .and("include", `/${Cypress.env("sub_account")}/trip/`)
    .then((href) => {
      cy.visit(href);
    });

    cy.createTrip();
  })
  
  it("Should allow user to create a draft expense", () => {
    cy.get("#primary-nav > div > a.expenses")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/expenses/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.get("a.button")
      .click();

    cy.url()
      .should('include', `/${Cypress.env("sub_account")}/expenses/new/`);

    cy.wait(2000);

    cy.fixture("expense").then((expenseInfo) => {
      cy.get("#date-payee")
        .type(expenseInfo.payee);

      cy.get("#amount-location")
        .type(expenseInfo.total);

      cy.get('#id_paid').should('have.value', 'True');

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

      cy.get('#id_expensed_by').contains(expenseInfo.expensedBy)
        .filter(':first').then(option => {
          cy.get('#id_expensed_by')
            .select(option.val());
        });

      cy.get('select[name="account"]')
        .eq(1).select(expenseInfo.category);

      cy.get('select[name="account"]').eq(1)
        .should('contain', `${expenseInfo.category}`)

      cy.get(".line-amount")
        .type(expenseInfo.total)

      cy.get('.add-association')
        .click()

      cy.contains('Trips')
        .should('exist');

      cy.contains('Aircraft')
        .should('exist');

      cy.contains('Overhead')
        .should('exist');

      cy.get('.show-legs').first()
        .click()

      cy.contains("Leg - ")
        .should("exist");

      cy.get('.legs a').first()
        .should("have.css", "color").and("eq", "rgb(45, 103, 173)")

      cy.get('.legs a')
        .first().click()

      cy.get('.tracked-item-heading')
        .should("have.css", "color").and("eq", "rgb(96, 91, 90)")

      cy.get('a.select-leg').first()
        .invoke('attr', 'data-title').then((dataTitle) => {
          cy.contains(dataTitle).should("exist")
        });

      cy.get("#expense-form-draft-submit-bottom")
        .click()

      cy.contains(`${expenseInfo.payee}`)
        .should("exist")

      cy.get("#primary-nav > div > a.inbox")
        .should("have.attr", "href")
        .and("include", `/${Cypress.env("sub_account")}/dashboard/`)
        .then((href) => {
          cy.visit(href);
        });

      cy.get("#primary-nav > div > a.expenses")
        .should("have.attr", "href")
        .and("include", "/awarnys-aviation/expenses/")
        .then((href) => {
          cy.visit(href);
        });

      cy.get('.list-item')
        .first().click()

      cy.contains(`${expenseInfo.payee}`)
        .should("exist")

      cy.contains("- Draft")
        .should("exist")
    })
  })
})