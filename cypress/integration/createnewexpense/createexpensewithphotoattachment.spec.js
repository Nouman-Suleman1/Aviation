import '../../support/commands';

context("ViewExpenses-ClickInRecord", () => {

  before(() => {
    cy.login(Cypress.env("email"), Cypress.env("password"));
    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should('have.attr', 'href').and('include', `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      })

    cy.url().
      should('include', `/${Cypress.env("sub_account")}/dashboard/`);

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

  it("Should create an expense with an attachment", () => {

    cy.get("#primary-nav > div > a.expenses")
      .should("have.attr", "href")
      .and("include", "/awarnys-aviation/expenses/")
      .then((href) => {
        cy.visit(href);
      });

    cy.url()
      .should('include', '/awarnys-aviation/expenses/');

    cy.get("a.button")
      .click();

    cy.url()
      .should('include', '/awarnys-aviation/expenses/new/');

    cy.fixture("expense").then((expenseInfo) => {
      cy.get("#date-payee")
        .type(expenseInfo.payee);

      cy.get("#amount-location")
        .type(expenseInfo.total);

      cy.get('#id_paid')
        .should('have.value', 'True');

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
        .should('contain', `${expenseInfo.category}`);

      cy.fixture('testPicture.png').then((fileContent) => {
        cy.get('#id_attachments').attachFile({
          fileContent: fileContent,
          fileName: 'testPicture.png',
          mimeType: 'image/png',
        });
      });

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

      cy.get('#attachment')
        .should('contain', "testPicture");

      cy.get('#attachments-list')
        .find('#attachment')
        .first().click();

      cy.wait(3000);

      cy.window().then((newWindow) => {
        cy.get('img').should('be.visible');
      });

      cy.get(".inbox")
        .click();

      cy.url()
        .should('include', `/${Cypress.env("sub_account")}/dashboard/`);

      cy.get('.icon')
        .first().should("exist");

      cy.get('td.receipt.attachment-preview')
        .find('span[data-icon="📎"]').first()
        .click();

      cy.wait(3000)

      cy.contains(`${expenseInfo.payee}`)
        .should("exist");

      cy.contains("- Draft")
        .should("exist");

      cy.get('#attachments-list')
        .find('#attachment')
        .should('exist');

      cy.get('#attachments-list')
        .find('#attachment')
        .first().click();

      cy.wait(3000);

      cy.window().then((newWindow) => {
        cy.get('img').should('be.visible');
      });
    });
  });
})