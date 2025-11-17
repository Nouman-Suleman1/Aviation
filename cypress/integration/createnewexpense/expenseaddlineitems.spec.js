import "../../support/commands";

context("AddLineItems-LineItemFields", () => {
  it("Should allow user to verfiy the fields in an expense line item", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should("have.attr", "href")
      .and("include", `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      });

    cy.url()
      .should("include", `/${Cypress.env("sub_account")}/dashboard/`);

    cy.get("#primary-nav > div > a.expenses")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/expenses/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.get("a.button")
      .click();

    cy.url()
      .should("include", `/${Cypress.env("sub_account")}/expenses/new/`);

    cy.fixture("expense").then((expenseInfo) => {
      cy.get("#date-payee")
        .type(expenseInfo.payee);

      cy.get("#amount-location")
        .type(`${expenseInfo.total}`);

      cy.get("#id_paid")
        .should("have.value", "True");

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

      cy.get(".amount > .line-amount")
        .should("have.value", `${expenseInfo.total}.00`);

      cy.get("input[name='charge_units']")
        .should("have.value", "");

      cy.get('.category.field.select select[name="account"]').then((selectElement) => {
        let isSorted = true;
        cy.wrap(selectElement)
          .should('be.visible');

        cy.wrap(selectElement)
          .find('option').should('have.length.gt', 0);

        cy.wrap(selectElement)
          .find('option').should("have.length.gt", 20);

        cy.wrap(selectElement).find('optgroup').each((optgroup) => {
          let optionTexts = [];

          cy.wrap(optgroup).find('option').each((option) => {
            let optionText = option.text();
            optionTexts.push(optionText);
          }).then(() => {
            for (let i = 1; i < optionTexts.length; i++) {
              if (optionTexts[i] < optionTexts[i - 1]) {
                isSorted = false;
                break;
              }
            }
          });
        }).then(() => {
          expect(isSorted).to.be.true;
        });
      });
    });
  });
});