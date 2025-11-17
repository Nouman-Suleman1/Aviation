import "../../support/commands";

context('AddAttachmentToAircraft', () => {
	it('Should add attachment to aircraft', () => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

		cy.url()
      .should('include', '/identity/client/');
    
    /// identity
    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should('have.attr', 'href').and('include', 'awarnys-aviation')
      .then((href) => {
        cy.visit(href);
      })
    
		cy.url()
      .should('include', `/${Cypress.env("sub_account")}/dashboard/`);
    
    /// click aircraft link
    cy.get('#primary-nav > div > a.aircraft')
      .should('have.attr', 'href').and('include', `/${Cypress.env("sub_account")}/track/aircraft/`)
      .then((href) => {
        cy.visit(href);
      })
    
    cy.url()
      .should('include', `/${Cypress.env("sub_account")}/track/aircraft/`);

    cy.createAircraft();
    
    cy.url()
      .should("match", new RegExp(`/${Cypress.env("sub_account")}/track/aircraft/\\d+/`));

    /// click EDIT button
    cy.get('#aircraft > header > nav.actions > a.edit')
      .click();
    
    cy.url()
      .should("match", new RegExp(`/${Cypress.env("sub_account")}/track/aircraft/\\d+/edit/`));

    /// click ATTACHMENTS button
    cy.get('#attachments > a.button-add')
			.click();
    
    /// select an attachment
    cy.fixture('test-doc.docx').then(fileContent => {
        cy.get('input[type="file"]').attachFile({
            fileContent: fileContent.toString(),
            fileName: 'test-doc.docx',
            mimeType: 'docx'
        });
    });

    cy.get('#attachments-list > li span.filename')
      .first().contains('test-doc.docx');
    
    /// click SAVE button
    cy.get('#aircraft-new > form > header > nav > button')
			.click();

    cy.get('ul#receipts-list li.receipt')
      .should('have.length', 1);  
	});
});