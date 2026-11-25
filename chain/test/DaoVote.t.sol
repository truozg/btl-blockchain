// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {DaoVote} from "../src/DaoVote.sol";

interface Vm {
    function prank(address sender) external;
    function warp(uint256 timestamp) external;
    function expectRevert(bytes4 selector) external;
}

contract DaoVoteTest {
    Vm private constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    DaoVote private dao;
    uint64 private deadline;
    address private constant OTHER = address(1);
    address private constant THIRD = address(2);

    function setUp() public {
        address[] memory members = new address[](3);
        members[0] = address(this);
        members[1] = OTHER;
        members[2] = THIRD;
        dao = new DaoVote(members, 5_000);
        deadline = uint64(block.timestamp + 3600);
        dao.createProposal(deadline);
    }

    function testRoundsQuorumUpAndFinalizesMajority() public {
        require(dao.quorumCount() == 2);
        dao.vote(1, true);
        vm.prank(OTHER);
        dao.vote(1, true);
        vm.warp(deadline);
        dao.finalize(1);
        (uint256 yes, uint256 no, bool quorum, bool passed, bool done) = dao.result(1);
        require(yes == 2 && no == 0 && quorum && passed && done);
    }

    function testTieDoesNotPassWithQuorum() public {
        dao.vote(1, true);
        vm.prank(OTHER);
        dao.vote(1, false);
        vm.warp(deadline);
        dao.finalize(1);
        (,, bool quorum, bool passed,) = dao.result(1);
        require(quorum && !passed);
    }

    function testDoesNotPassBelowQuorum() public {
        dao.vote(1, true);
        vm.warp(deadline);
        dao.finalize(1);
        (,, bool quorum, bool passed,) = dao.result(1);
        require(!quorum && !passed);
    }

    function testCannotVoteTwice() public {
        dao.vote(1, true);
        vm.expectRevert(DaoVote.DuplicateVote.selector);
        dao.vote(1, false);
    }

    function testOnlyMembersCanVote() public {
        vm.expectRevert(DaoVote.NotMember.selector);
        vm.prank(address(100));
        dao.vote(1, true);
    }

    function testAtDeadlineVotingClosed() public {
        vm.warp(deadline);
        vm.expectRevert(DaoVote.VotingClosed.selector);
        dao.vote(1, true);
    }

    function testCannotFinalizeEarlyOrTwice() public {
        vm.expectRevert(DaoVote.VotingOpen.selector);
        dao.finalize(1);
        vm.warp(deadline);
        dao.finalize(1);
        vm.expectRevert(DaoVote.AlreadyFinalized.selector);
        dao.finalize(1);
    }

    function testConstructorRejectsDuplicateMembers() public {
        address[] memory members = new address[](2);
        members[0] = OTHER;
        members[1] = OTHER;
        vm.expectRevert(DaoVote.InvalidConfig.selector);
        new DaoVote(members, 1000);
    }

    function testFuzzQuorumRounding(uint16 bps) public {
        bps = 1 + bps % 10_000;
        address[] memory members = new address[](3);
        members[0] = address(this);
        members[1] = OTHER;
        members[2] = THIRD;
        DaoVote testDao = new DaoVote(members, bps);
        uint256 quorum = testDao.quorumCount();
        require(quorum * 10_000 >= 3 * uint256(bps));
        require((quorum - 1) * 10_000 < 3 * uint256(bps));
    }
}
