context("EditExpense-RemoveAttachmentFromExpense", () => {
  before(() => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .click();

    cy.url()
      .should("include", `/${Cypress.env("sub_account")}/dashboard/`);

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

      cy.fixture('testPicture.png').then((fileContent) => {
        cy.get('#id_attachments').attachFile({
          fileContent: fileContent,
          fileName: 'testPicture.png',
          mimeType: 'image/png',
        });
      });

      cy.get("#expense-form-draft-submit-bottom")
        .click();
    });
  });

  it("Should allow to edit an expense by removing attachment", () => {

    cy.get('#primary-nav > div > a.inbox')
      .should('have.attr', 'href')
      .and('include', `/${Cypress.env("sub_account")}/dashboard/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.wait(2000);

    cy.get('td.receipt.attachment-preview')
      .find('span[data-icon="📎"]').first()
      .click();

    cy.get(".expense-nav-top .edit")
      .click();

    cy.url()
      .should("match", new RegExp(`/${Cypress.env("sub_account")}/expenses/\\d+/edit/`));

    cy.get('#attachments-list li:first-child')
      .trigger('mouseover');

    cy.wait(2000);

    cy.get('#attachments-list li:first-child .delete')
      .click({ force: true });

    cy.get('#attachments-list li.receipt')
      .should('not.exist');

    cy.get('#attachments-list')
      .find('a').should('not.exist');
  });
});