context("ViewAircraftAttachments", () => {
  it("Should show aircraft attachments", () => {
    const { email, password, sub_id, sub_account, username } = Cypress.env();

    cy.login(email, password);
    cy.goToSubaccount(sub_id, sub_account, username);
    cy.clickAircraftLink(sub_account);

    let attach_file = true;
    cy.createAircraft(attach_file);
    /// click the attachment link
    cy.wait(2000);
    cy.get("#receipts-list > li > a").first().click();

    cy.task("isFileExists", "testPicture.png").should("equal", true);
  });
});
