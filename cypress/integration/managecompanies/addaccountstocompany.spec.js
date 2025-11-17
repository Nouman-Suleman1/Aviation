context('AddAccountsToCompany', () => {
	it('Should add accounts to commpany', () => {
    /// login
		cy.visit('/');

		cy.get('#id_email')
			.type('caren@brush.cc', { delay: 30 })
			.should('have.value', 'caren@brush.cc');

		cy.get('#id_password')
			.type('Awarnys', { delay: 30 });

		cy.get('#login-button')
			.click();

		cy.url().should('include', '/identity/client/');
    
    /// identity
    cy.get('#sign-in > div > ul > li:nth-child(2) > a')
      .should('have.attr', 'href').and('include', 'awarnys-aviation')
      .then((href) => {
        cy.visit(href);
      })
    
		cy.url().should('include', '/awarnys-aviation/dashboard/');
    
    /// click manage link
    cy.get('#top-nav-right > a.manage')
      .should('have.attr', 'href').and('include', '/user/list')
      .then((href) => {
        cy.visit(href);
      })
    
    cy.url().should('include', '/awarnys-aviation/user/list/');
    
    /// click 'Companies' from the left menu
    cy.get('#main > div.nav-panel > nav > ul > li.companies.icon > a')
      .should('have.attr', 'href').and('include', '/awarnys-aviation/company/list/')
      .then((href) => {
        cy.visit(href);
      })
    
    cy.get('#company-list-table > tbody > tr:visible').first().click()

    //click add button for accounts
    cy.get('.js-add-account').click()

    cy.get('input[id="id_name"]').invoke('val').then((company_name) => {

      //generate random account name and input to new account name
      var chars_for_new_account = 'abcdefghijklmnopqrstuvwxyz1234567890';
      var random_account_name = '';
      for(var ii=0; ii<15; ii++){
        random_account_name += chars_for_new_account[Math.floor(Math.random() * chars_for_new_account.length)];
      }
      cy.get('.account-new > td:nth-child(2) > div > input').type(random_account_name)

      //select 'Bank Account' from the Account Type dropdown
      cy.get('.account-type > div > div > a').click()
      cy.wait(150)
      cy.get('.account-type > div > div > div > ul > li:nth-child(2)').click({ force: true })

      //click update button
      cy.get('#edit-company-submit').click()
      cy.wait(3000);

      // click updated company
      cy.get('#company-list-table > tbody > tr').contains(company_name).click()

      //verify added account exists on updated company
      cy.wait(3000)
      cy.get('.accounts-table input').each(($el, index, $list) => {
        if( $el.attr('value') === random_account_name ){
          console.log("find")
        }        
      });
    })
	});
});