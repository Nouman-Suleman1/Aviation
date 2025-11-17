import "../../support/commands";

context("ViewExpenses - SortExpenseList", () => {
  before(() => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should("have.attr", "href")
      .and("include", `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
        cy.url()
          .should('include', `/${Cypress.env("sub_account")}/dashboard/`);
      });

    cy.get('#primary-nav > div > a.aircraft')
      .click();

    cy.createAircraft();

    cy.get("#primary-nav > div > a.trips")
      .click();

    cy.createTrip();

    cy.get("#primary-nav > div > a.expenses")
      .click();

    cy.get("a.button")
      .click();

    for (let i = 0; i < 4; i++) {
      cy.fixture("expense").then((expenseInfo) => {
        cy.get("#date-payee")
          .type(expenseInfo.payee + " " + i);

        cy.get("#amount-location")
          .type(expenseInfo.total + i);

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
          .eq(1).select(expenseInfo.category);
      });

      cy.get('.add-association')
        .click();

      if (i % 2 === 0) {
        cy.get('.show-legs').first()
          .click();

        cy.get('.legs a')
          .first().click(); 
      } else {
        cy.get('.tabs .aircraft')
          .click();

        cy.wait(1000);

        cy.get('.tracked-list.aircraft li')
          .find('.tracked-select').first().click();
      }
      cy.get('.line-item-date input.hasDatepicker')
        .clear().type('{selectall}{backspace}');

      cy.get('.line-item-date input.hasDatepicker')
        .type(Cypress.moment().add(i, "day").format("YYYY-MM-DD"));

      cy.get("#expense-form-draft-submit-bottom")
        .click();

      cy.wait(2000);

      cy.get("#primary-nav > div > a.expenses")
        .click();

      cy.get("a.button")
        .click();
    }
  })

  it("Should list expenses in a sorted way by expense date and then by association type", () => {
    cy.get("#primary-nav > div > a.expenses")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/expenses/`)
      .then((href) => {
        cy.visit(href);
      });

    const expenses = { date: [], associationType: [] }
    cy.get('.association-img')
      .then((associationImage) => {
        associationImage.each((index, element) => {
          const value = Cypress.$(element).attr('value');
          expenses.associationType.push(parseInt(value))
        });
      });

    cy.get('.line-item-date')
      .then((dateElements) => {
        dateElements.each((index, element) => {
          const dateText = element.innerText.trim();
          const dateParts = dateText.split('-').map(part => parseInt(part.trim()));
          expenses.date.push(new Date(dateParts[0], dateParts[1] - 1, dateParts[2]));
        });
        for (let j = 0; j < expenses.date.length - 1; j++) {
          if (expenses.date[j] === expenses.date[j + 1]) {
            cy.wrap(expenses.associationType[j]).should('be.gte', expenses.associationType[j + 1]);
          } else {
            cy.wrap(expenses.date[j]).should('be.gte', expenses.date[j + 1]);
          }
        }
      });
  });
});