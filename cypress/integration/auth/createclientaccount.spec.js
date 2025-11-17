context('CreateClientAccount', () => {
	it('Should allow a visitor to sign-up', () => {
    var chars_for_name = 'abcdefghijklmnopqrstuvwxyz';
    var random_first_name = '';
    var random_last_name = '';
    var random_email = '';
    var random_password = '';
    var random_company = '';
    var random_short_name = '';
    for(var ii=0; ii<15; ii++){
      random_first_name += chars_for_name[Math.floor(Math.random() * chars_for_name.length)];
      random_last_name += chars_for_name[Math.floor(Math.random() * chars_for_name.length)];
      random_email += chars_for_name[Math.floor(Math.random() * chars_for_name.length)];
      random_password += chars_for_name[Math.floor(Math.random() * chars_for_name.length)];
      random_company += chars_for_name[Math.floor(Math.random() * chars_for_name.length)];
      random_short_name += chars_for_name[Math.floor(Math.random() * chars_for_name.length)];
    }
    random_email += '@domain.com'

    const userInfo = {
      firstName: random_first_name,
      lastName: random_last_name,
      email: random_email,
      password: random_password,
      company: random_company,
      shortName: random_short_name
    }
    
    // Sign-up user
		cy.visit('/');

		cy.get('#signup-button')
      .click()
    cy.url().should('include', '/sign-up')

		cy.get('#id_first_name')
			.type(userInfo.firstName);
    
    cy.get('#id_last_name')
			.type(userInfo.lastName);
    
    cy.get('#id_email')
			.type(userInfo.email);
    
    cy.get('#id_password1')
			.type(userInfo.password);
    
    cy.get('#id_password2')
			.type(userInfo.password);
    
    cy.get('#id_company')
			.type(userInfo.company);
    
    cy.get('#id_short_name')
			.type(userInfo.shortName);
    
    cy.get('#service_level-Corporate')
			.click();

		cy.get('#signup-create-button')
			.click({ delay: 200 });

    cy.url().should('include', `/?next=/${userInfo.shortName}/welcome/`)

    cy.get("#id_email")
      .type(userInfo.email);

    cy.get("#id_password")
      .type(userInfo.password);

    cy.get("#login-button")
      .click();
    
    cy.url().should("include", `/${userInfo.shortName}/dashboard/`)
	});

  it("Sign-Up Failure", () => {

    cy.visit("/")

    cy.get("#signup-button")
      .click();

    cy.get("#id_first_name")
      .type("firstName");

    cy.get("#id_last_name")
      .type("lastName");

    cy.get("#id_email")
      .type("firstlast@domain.com");

    cy.get("#signup-create-button")
      .click();

    cy.get("#id_password1")
      .type("password");

    cy.get("#id_password2")
      .type("password");

    cy.get("#id_company")
      .type("company");

    cy.get("#id_short_name")
      .type("company");

    cy.get("#signup-create-button")
      .click();

    cy.get("#plans-error")
    .should("have.text", "Please select a plan");
  });
});