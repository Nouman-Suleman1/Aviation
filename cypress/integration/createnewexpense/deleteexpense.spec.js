
context("DeleteAnExpense", () => {
    beforeEach(() => {
      cy.visit("/")
      
      cy.get("#id_email")
        .type(Cypress.env("email"), { delay: 30 });

      cy.get("#id_password")
        .type(Cypress.env("password"), { delay: 30 });

      cy.get("#login-button")
        .click();

      cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
        .should("have.attr", "href")
        .and("include", Cypress.env("sub_account"))
        .then((href) => {
          cy.visit(href);
        });

      cy.get("#primary-nav > div > a.expenses")
        .should("have.attr", "href")
        .and("include", "/awarnys-aviation/expenses/")
        .then((href) => {
          cy.visit(href);
        });
    })

    it("Should select the first expense from the list to delete if exists", () => {
      cy.wait(2000);

      cy.get(".table-wrapper .list-item").then(($totalExpense) => {
        if ($totalExpense.length-1 > 0){
          cy.get('.table-wrapper .list-item').first()
            .click();

          cy.contains("Delete")
            .click();

          cy.get('.button.blue')
            .click();

          cy.url()
            .should("include", "/awarnys-aviation/expenses/");
        }
        else{
          cy.wait(2000);
        }
      });
    });

    it("Should create a new draft expense and then delete it", () => {
      cy.wait(2000);

      cy.get("#primary-nav > div > a.expenses")
      .should("have.attr", "href")
      .and("include", "/awarnys-aviation/expenses/")
      .then((href) => {
        cy.visit(href);  
      });

      cy.get("a.button")
        .click();

      cy.get("#date-payee")
        .type("TESTING USER ")

      cy.get("#amount-location")
        .type(2);

      cy.get("#expense-form-draft-submit-bottom")
        .click();

      cy.url()
        .should('match', /\/awarnys-aviation\/expenses\/\d+/);
      cy.contains("Delete")
        .click();

      cy.get('.button.blue')
        .click();

      cy.url()
        .should("include", "/awarnys-aviation/expenses/");
  });
});  