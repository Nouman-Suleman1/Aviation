import "../../support/commands";

context("ViewOverhead-ViewOverheadExpense", () => {
  before(() => {
    cy.login(Cypress.env("email"), Cypress.env("password"))

    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .click();

    cy.get("#primary-nav > div > a.overhead")
      .click();

    cy.get("#overhead-index > header > nav > a")
      .click();

    cy.get('input[name="title"]')
      .type("Overhead");

    cy.get('input[name="description"]')
      .type("Overhead description");

    cy.get(".actions .button")
      .click();

    cy.get("#primary-nav > div > a.expenses")
      .click();

    cy.get("a.button")
      .click();

    cy.fixture("expense").then((expenseInfo) => {
      cy.get("#date-payee")
        .type(expenseInfo.payee);

      cy.get("#amount-location")
        .type(expenseInfo.total);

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

      cy.get('select[name="account"]')
        .eq(1).select(expenseInfo.category);

      cy.get(".add-association")
        .click();

      cy.get(".tabs .overhead")
        .click();

      cy.get('.tracked-list.overhead li')
        .find('.tracked-select').first().click();

      cy.get("#expense-form-draft-submit-bottom")
        .click();

      cy.get("#primary-nav > div > a.inbox")
        .click();
    });
  });

  it("Should allow to view expense with an assoicated overhead", () => {

    cy.url()
      .should("include", `/${Cypress.env("sub_account")}/dashboard/`)

    cy.get("#primary-nav > div > a.overhead")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/overhead/`)
      .then((href) => {
        cy.visit(href)
      });

    cy.get("#overhead-table tbody tr:nth-child(1)")
      .click();

    cy.url()
      .should("match", new RegExp(`/${Cypress.env("sub_account")}/overhead/\\d+/`));
      
    cy.get(".actions .related-link")
      .click();

    cy.url()
      .should('match', new RegExp(`/${Cypress.env("sub_account")}/expenses/\\?overhead=\\d+`));

    cy.get(".flagged.list-item").first().within(() => {
      cy.get(".trip-name")
        .contains("Overhead")

      cy.get('.association-img')
        .invoke('attr', 'title')
        .then((title) => {
          expect(title).to.equal('Expense associated with an overhead.');
        });
    });
  });
});