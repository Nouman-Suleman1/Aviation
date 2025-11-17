context('AddNewAdmin', () => {
	it('Should add a new admin', () => {
    //generate random email, firstName, lastName for new admin.
    var chars_for_email = 'abcdefghijklmnopqrstuvwxyz1234567890';
    var random_email = '';
    for(var ii=0; ii<15; ii++){
      random_email += chars_for_email[Math.floor(Math.random() * chars_for_email.length)];
    }
    random_email += '@domain.com';

    var chars_for_name = 'abcdefghijklmnopqrstuvwxyz';
    var random_first_name = '';
    var random_last_name = '';
    for(var ii=0; ii<15; ii++){
      random_first_name += chars_for_name[Math.floor(Math.random() * chars_for_name.length)];
      random_last_name += chars_for_name[Math.floor(Math.random() * chars_for_name.length)];
    }

    const userInfo = {
      email: 'caren@brush.cc',
      password: 'Awarnys',
    }
    
    const newAdmin = {
      firstName: random_first_name,
      lastName: random_last_name,
      email: random_email
    }
    
		cy.visit('/');

		cy.get('#id_email')
			.type(userInfo.email, { delay: 30 })
			.should('have.value', userInfo.email);

		cy.get('#id_password')
			.type(userInfo.password);

		cy.get('#login-button')
			.click();

      cy.url().should('include', '/identity/client/');
    
      /// identity
      cy.get('#sign-in > div > ul > li:nth-child(2) > a')
        .should('have.attr', 'href').and('include', 'awarnys-aviation')
        .then((href) => {
          cy.visit(href);
        })
      
      /// click manage link
      cy.get('#top-nav-right > a.manage')
      .should('have.attr', 'href').and('include', '/awarnys-aviation/user/list/')
      .then((href) => {
        cy.visit(href);
      })    
    
    //add new admin
    cy.get('#person-add')
      .click()
    
    cy.get('#id_first_name')
      .type(newAdmin.firstName)
    
    cy.get('#id_last_name')
      .type(newAdmin.lastName)
    
    cy.get('#id_email')
      .type(newAdmin.email)
    
    cy.get('#id_active')
      .check().should('be.checked')
    
    cy.get('#id_admin')
      .check().should('be.checked')
    
    cy.get('#add-person-button')
      .click()

    cy.wait(3000);

    // check new admin is added
    cy.get('.user-account-info')
      .contains(newAdmin.firstName + ' ' + newAdmin.lastName)
	});
});