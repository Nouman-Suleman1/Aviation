context('AddNewUser', () => {
	it('Should add a new user', () => {
    let userInfo = {
      email: 'caren@brush.cc',
      password: 'Awarnys',
    }
    
    //generate random email, firstName, lastName for new user.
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

    let newUser = {
      firstName: random_first_name,
      lastName: random_last_name,
      email: random_email
    }

		cy.visit('/');

    //input login info and click login button
		cy.get('#id_email')
			.type(userInfo.email, { delay: 30 })
			.should('have.value', userInfo.email);

		cy.get('#id_password')
			.type(userInfo.password, { delay: 30 });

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
    
    //click add person button
    cy.get('#person-add')
      .click()
    
    //Enter data to fields of add person dialog
    cy.get('#id_first_name')
      .type(newUser.firstName)
    
    cy.get('#id_last_name')
      .type(newUser.lastName)
    
    cy.get('#id_email')
      .type(newUser.email)
    
    //verify the active checkbox defaults to being selected
    cy.get('#id_active')
      .check().should('be.checked')
    
    cy.url().should('include', '/awarnys-aviation/user/list/')

    //click add person button
    cy.get('#add-person-button')
      .click()
    cy.wait(3000);

    //check the new user is displayed on manage page.
    let newUserName = newUser.firstName + ' ' + newUser.lastName;
    cy.get('.user-account-info')
      .contains(newUser.firstName + ' ' + newUser.lastName)
	});
});