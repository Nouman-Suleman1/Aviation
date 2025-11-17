context('AddAircraft', () => {
	it('Should add aircraft', () => {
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
    
    /// click aircraft link
    cy.get('#primary-nav > div > a.aircraft')
      .should('have.attr', 'href').and('include', '/awarnys-aviation/track/aircraft/')
      .then((href) => {
        cy.visit(href);
      })
    
    cy.url().should('include', '/awarnys-aviation/track/aircraft/');
    
    /// click ADD button
    cy.get('#aircraft-index > header > nav > a')
      .should('have.attr', 'href').and('include', '/awarnys-aviation/track/aircraft/new/')
      .then((href) => {
        cy.visit(href);
      })
    
    /// enter required information  tail number, make, model, serial number, owner, lease rate    
    var chars_for_random = 'abcdefghijklmnopqrstuvwxyz1234567890';
    var random_tail_number = '';
    var random_make = '';
    var random_model = '';
    for(var ii=0; ii<15; ii++){
      random_tail_number += chars_for_random[Math.floor(Math.random() * chars_for_random.length)];
      random_make += chars_for_random[Math.floor(Math.random() * chars_for_random.length)];
      random_model += chars_for_random[Math.floor(Math.random() * chars_for_random.length)];
    }
    cy.get('#id_tail_number').type(random_tail_number, { delay: 30 });
    cy.get('#id_make').type(random_make, { delay: 30 });
    cy.get('#id_model').type(random_model, { delay: 30 });
    cy.get('#id_serial_number').type('1234', { delay: 30 });
    cy.get('#id_owner_chosen > a').click()
    cy.get('#id_owner_chosen > div.chosen-drop > ul > li').eq(1).click()
    // cy.get('#id_owner').select('Canyon VI Aviation, LLC').should('have.value', '34');
    cy.get('#id_rate').type('20', { delay: 30 });
    
    /// enter non-required information  engine hours, carrying capacity, fuel capacity, date purchased, purchase price, date sold, sale price
    cy.get('#id_engine_hours').type('10', { delay: 30 });
    cy.get('#id_carrying_capacity').type('100', { delay: 30 });
    cy.get('#id_fuel_capacity').type('100', { delay: 30 });
    cy.get('#id_date_purchased').type('2021-04-11', { delay: 30 });
    cy.get('[data-target=id_purchase_price]').type('200', { delay: 30 });
    cy.get('#id_date_sold').type('2021-04-13', { delay: 30 });
    cy.get('[data-target=id_sale_price]').type('300', { delay: 30 });
    
    /// click SAVE button
    cy.get('#aircraft-new > form > header > nav > button')
			.click();
    cy.wait(3000)
    cy.visit('/awarnys-aviation/track/aircraft')
    cy.wait(3000)
    
    // verify added aircraft information exists
    cy.get('#aircraft-table > tbody > tr > td:nth-child(1)').contains(random_make)
    cy.get('#aircraft-table > tbody > tr > td:nth-child(2)').contains(random_model)
    cy.get('#aircraft-table > tbody > tr > td:nth-child(3)').contains(random_tail_number)
	 });
});