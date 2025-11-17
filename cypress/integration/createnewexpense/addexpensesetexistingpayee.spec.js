import "../../support/commands";

context("AddExpenses-SelectExistingPayee", () => {
  before(() => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should('have.attr', 'href').and('include', `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      })

    cy.get("#primary-nav > div > a.aircraft")
      .click();

    cy.createAircraft();

    cy.get("#primary-nav > div > a.trips")
      .click();

    cy.createTrip();

    cy.get("#primary-nav > div > a.expenses")
      .click();

    cy.get("a.button")
      .click();

    cy.fixture("expense").then((expenseInfo) => {
      cy.get("#date-payee")
        .type(expenseInfo.payee);

      cy.get("#amount-location")
        .type(expenseInfo.total);

      cy.get("#expense-form-draft-submit-bottom")
        .click();
    })
  })

  it("Should add an expense by selecting payee from the existing payees", () => {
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

    cy.fixture("expense").then((expenseInfo) => {
      cy.get("#date-payee")
        .type(expenseInfo.payee[0], { delay: 30 });

      cy.get('.ui-autocomplete.ui-menu')
        .should('be.visible');

      cy.get(".ui-autocomplete.ui-menu li")
        .should("have.length.greaterThan", 0);

      cy.contains('.ui-autocomplete.ui-menu li', expenseInfo.payee)
        .first().click();

      cy.get("#amount-location")
        .type(expenseInfo.total);

      cy.get('#id_paid')
        .should('have.value', 'True');

      cy.get(".account-payable select")
        .filter((index, selectElement) => {
          let options = Cypress.$(selectElement).find("option");
          let desiredOption = options.filter(`:contains(${expenseInfo.paidWith})`).first();
          return desiredOption.length > 0;
        }).then(($selectElement) => {
          let desiredOption = $selectElement.find(`option:contains(${expenseInfo.paidWith})`).first();
          let desiredValue = desiredOption.val();
          cy.wrap($selectElement).select(desiredValue);
        });

      cy.get("#id_expensed_by").contains(expenseInfo.expensedBy)
        .filter(":first").then(option => {
          cy.get("#id_expensed_by")
            .select(option.val());
        });

      cy.get(".payment-date input.hasDatepicker")
        .clear().type("{selectall}{backspace}");

      cy.get(".payment-date input.hasDatepicker")
        .type(Cypress.moment().add(1, "day").format("YYYY-MM-DD"));

      cy.get('select[name="account"]')
        .eq(1).select(expenseInfo.category);

      cy.get('select[name="account"]').eq(1)
        .should('contain', `${expenseInfo.category}`)

      cy.get(".line-amount")
        .type(expenseInfo.total);

      cy.get(".add-association")
        .click();

      cy.contains("Trips")
        .should("exist");

      cy.contains("Aircraft")
        .should("exist");

      cy.contains("Overhead")
        .should("exist");

      cy.get(".show-legs").first()
        .click();

      cy.get(".legs a").first()
        .should("have.css", "color").and("eq", "rgb(45, 103, 173)")

      cy.get(".legs a")
        .first().click();

      cy.get(".js-existing-association .tracked-item-heading").then(($association) => {
        cy.get('.category.field.select select[name="account"]').then(($category) => {
          let firstElement = $association.index();
          let secondElement = $category.index();
          cy.get($association)
            .should("have.css", "font-weight", "700");

          expect(firstElement).to.be.lessThan(secondElement);
        });
      });

      cy.get("#expense-form-draft-submit-bottom")
        .click();

      cy.url()
        .should("match", new RegExp(`/${Cypress.env("sub_account")}/expenses/\\d+`));

      cy.contains(`${expenseInfo.payee}`)
        .should("exist");

      cy.get(".inbox")
        .click();

      cy.url()
        .should("include", `/${Cypress.env("sub_account")}/dashboard/`)

      cy.get('#dashboard-expenses-table tbody tr')
        .should('have.length.greaterThan', 0);

      cy.get('#dashboard-expenses-table tbody tr:first-child td')
        .contains('Draft')
        .should('exist');

      cy.get("#primary-nav > div > a.expenses").click()

      cy.get(".flagged.list-item").first().within(() => {
        cy.contains(".line-item-value", `${expenseInfo.payee}`)
          .should("exist");

        cy.contains(".line-item-value", Cypress.moment().format("YYYY-MM-DD"))
          .should("exist");
      });
    });
  });
})