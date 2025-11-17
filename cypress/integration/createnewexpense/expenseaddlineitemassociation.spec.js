import "../../support/commands";

context("AddLineItems-AddLineItemAssociation", () => {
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

    cy.get("#primary-nav > div > a.overhead")
      .click();

    cy.get("#overhead-index > header > nav > a")
      .click();

    cy.get('input[name="title"]')
      .type("Overhead")

    cy.get('input[name="description"]')
      .type("Overhead description")

    cy.get(".actions .button")
      .click();
  })

  it("Should associate an expense with line items", () => {
    cy.get("#primary-nav > div > a.expenses")
      .click();

    cy.url()
      .should("include", `/${Cypress.env("sub_account")}/expenses/`);

    cy.get("a.button")
      .click();

    cy.url()
      .should("include", `/${Cypress.env("sub_account")}/expenses/new/`);

    cy.fixture("expense").then((expenseInfo) => {
      cy.get("#date-payee")
        .type(expenseInfo.payee);

      cy.get("#amount-location")
        .type(expenseInfo.total);

      cy.get("#id_paid")
        .should("have.value", 'True');

      cy.get('.account-payable select')
        .filter((index, selectElement) => {
          let options = Cypress.$(selectElement).find('option');
          let desiredOption = options.filter(`:contains(${expenseInfo.paidWith})`).first();
          return desiredOption.length > 0;
        }).then(($selectElement) => {
          let desiredOption = $selectElement.find(`option:contains(${expenseInfo.paidWith})`).first();
          let desiredValue = desiredOption.val();
          cy.wrap($selectElement).select(desiredValue);
        });

      cy.get('#id_expensed_by').contains(expenseInfo.expensedBy)
        .filter(':first').then(option => {
          cy.get('#id_expensed_by')
            .select(option.val());
        });
    });

    cy.get('.payment-date input.hasDatepicker')
      .clear().type('{selectall}{backspace}');

    cy.get('.payment-date input.hasDatepicker')
      .type(Cypress.moment().add(1, "day").format("YYYY-MM-DD"));

    cy.get(".add-association")
      .click();

    cy.get(".ui-dialog")
      .should("be.visible");

    cy.get(".ui-dialog")
      .contains("Select Association");

    cy.get(".tracked-info .entire-trip")
      .first().click();

    cy.get('.js-existing-association .tracked-item-heading').then(($association) => {
      cy.get('.category.field.select select[name="account"]').then(($category) => {
        let firstElement = $association.index();
        let secondElement = $category.index();
        cy.get($association)
          .should("have.css", "font-weight", "700");

        expect(firstElement).to.be.lessThan(secondElement);
      });
    });
    cy.get('.js-existing-association .tracked-item-heading')
      .click();

    cy.get(".ui-dialog")
      .should("be.visible").and("contain", "Select Association");

    cy.get('.tabs .aircraft')
      .eq(1).click();

    cy.wait(1000);

    cy.get('.tracked-list.aircraft li')
      .find('.tracked-select').first().click();

    cy.get('.js-existing-association .tracked-item-heading').then(($association) => {
      cy.get('.category.field.select select[name="account"]').then(($category) => {
        let firstElement = $association.index();
        let secondElement = $category.index()
        expect(firstElement).to.be.lessThan(secondElement);
      });
    });

    cy.get('.js-existing-association .tracked-item-heading')
      .click();

    cy.get('.tabs .overhead')
      .eq(2).click();

    cy.get('.tracked-list.overhead li')
      .find('.tracked-select').first().click();

    cy.get('.js-existing-association .tracked-item-heading').then(($association) => {
      cy.get('.category.field.select select[name="account"]').then(($category) => {
        let firstElement = $association.index();
        let secondElement = $category.index()
        cy.get($association)
          .should("have.css", "font-weight", "700");

        expect(firstElement).to.be.lessThan(secondElement);
      });
    });
  });
});