import '../../support/commands';

context("AddExpensesSetPaidWithMethod", () => {
  let company_name = '';
  before(() => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should("have.attr", "href")
      .and("include", `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      });

    cy.url().
      should('include', `/${Cypress.env("sub_account")}/dashboard/`);

    cy.get("#nav-manage")
      .click();

    cy.url()
      .should("contain", `/${Cypress.env("sub_account")}/user/list/`);

    cy.get('li.companies.icon a')
      .click();

    cy.get("#company-add")
      .click();

    let chars_for_random = 'abcdefghijklmnopqrstuvwxyz1234567890';
    for (let ii = 0; ii < 10; ii++) {
      company_name += chars_for_random[Math.floor(Math.random() * chars_for_random.length)];
    }
    cy.get("input[name='name']")
      .type(company_name);

    cy.get("input[name='billinginfo-remittance_email']")
      .type(company_name + "@gmail.com");

    cy.get("input[name='billinginfo-name']")
      .type(company_name);

    cy.get("input[name='billinginfo-billing_email']")
      .type(company_name + "@gmail.com");

    cy.get('.footer .button')
      .click();

    cy.wait(2000);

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

  it("Should add expenses and set paid with method", () => {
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
        .type(expenseInfo.payee);

      cy.get("#amount-location")
        .type(expenseInfo.total);

      cy.get('#id_paid')
        .should('have.value', 'True');

      cy.get('.account-payable select')
        .filter((index, selectElement) => {
          const optgroup = Cypress.$(selectElement).find(`optgroup[label=${company_name}]`);
          return optgroup.length > 0;
        })
        .then(($selectElement) => {
          const optgroup = $selectElement.find(`optgroup[label=${company_name}]`);
          const desiredOption = optgroup.find(`option:contains(${expenseInfo.paidWith})`).first();
          const desiredValue = desiredOption.val();
          cy.wrap($selectElement).select(desiredValue);
        });

      cy.get('.field-account-payable-company')
        .should("have.css", "font-weight", "700");

      cy.get('.field-account-payable-company')
        .should("have.css", "color").and("eq", "rgb(84, 138, 200)");

      cy.get('#id_expensed_by').contains(expenseInfo.expensedBy)
        .filter(':first').then(option => {
          cy.get('#id_expensed_by')
            .select(option.val());
        });

      cy.get('select[name="account"]')
        .eq(1).select(expenseInfo.category);

      cy.get('select[name="account"]').eq(1)
        .should('contain', `${expenseInfo.category}`);

      cy.get(".line-amount")
        .type(expenseInfo.total);

      cy.get('.add-association')
        .click();

      cy.contains('Trips')
        .should('exist');

      cy.contains('Aircraft')
        .should('exist');

      cy.contains('Overhead')
        .should('exist');

      cy.get('.show-legs').first()
        .click();

      cy.contains("Leg - ")
        .should("exist");

      cy.get('.legs a').first()
        .should("have.css", "color").and("eq", "rgb(45, 103, 173)")

      cy.get('.legs a')
        .first().click();

      cy.get('.tracked-item-heading')
        .should("have.css", "color").and("eq", "rgb(96, 91, 90)");

      cy.get("#expense-form-draft-submit-bottom")
        .click();

      cy.contains(`${expenseInfo.payee}`)
        .should("exist");

      cy.contains(`Paid from ${company_name} > Credit Card on ${Cypress.moment().format("YYYY-MM-DD")}`)
    })
  });
});