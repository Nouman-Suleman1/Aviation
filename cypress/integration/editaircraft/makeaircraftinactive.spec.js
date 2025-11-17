const makeAircraftInactive = () => {
      /// click the aircraft link in the Make column
      cy.get("#aircraft-table > tbody > tr:visible").first().click();

      /// click EDIT button
      cy.get("#aircraft > header > nav.actions > a.edit").click();

      cy.get('input[id="id_make"]')
        .invoke("val")
        .then((make) => {
          /// de-select active checkbox
          cy.get("#id_active").uncheck();

          /// click UPDATE button
          cy.get("#aircraft-new > form > header > nav > button").click();

          cy.wait(3000);
          cy.visit("/awarnys-aviation/track/aircraft");
          cy.wait(3000);

          //check aircraft item was inactivated
          cy.get("#aircraft-table > tbody > tr:visible > td")
            .eq(0)
            .contains(make)
            .should("not.be.exist");
        });
};

context("MakeAircraftInactiveNoTripsOrExpenses", () => {
  it("Should make aircraft inactive no trips or expenses", () => {
    const { email, password, sub_id, sub_account, username } = Cypress.env();

    cy.login(email, password);
    cy.goToSubaccount(sub_id, sub_account, username);
    cy.clickAircraftLink(sub_account);
    makeAircraftInactive();
  });
});

context("MakeAircraftInactiveWithExpenseNoTrip", () => {
  it("Should make aircraft inactive with expense and no trip", () => {
    const { email, password, sub_id, sub_account, username } = Cypress.env();

    cy.login(email, password);
    cy.goToSubaccount(sub_id, sub_account, username);
    cy.clickAircraftLink(sub_account);
    makeAircraftInactive();
  });
});

context("MakeAircraftInactiveWithExpenseWithTrip", () => {
  it("Should make aircraft inactive with expense and trip", () => {
    const { email, password, sub_id, sub_account, username } = Cypress.env();

    cy.login(email, password);
    cy.goToSubaccount(sub_id, sub_account, username);
    cy.clickAircraftLink(sub_account);
    makeAircraftInactive();
  });
});
