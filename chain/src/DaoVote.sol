// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

contract DaoVote {
    struct Proposal {
        uint64 deadline;
        uint256 yes;
        uint256 no;
        bool finalized;
    }

    error InvalidConfig();
    error InvalidDeadline();
    error UnknownProposal();
    error NotMember();
    error DuplicateVote();
    error VotingClosed();
    error VotingOpen();
    error AlreadyFinalized();

    event ProposalCreated(uint256 indexed id, address indexed author, uint64 deadline);
    event VoteCast(uint256 indexed id, address indexed voter, bool support);
    event Finalized(uint256 indexed id, uint256 yes, uint256 no, bool quorum, bool passed);

    mapping(address => bool) public member;
    mapping(uint256 => Proposal) public proposals;
    mapping(uint256 => mapping(address => bool)) public voted;
    uint256 public immutable memberCount;
    uint256 public immutable quorumCount;
    uint256 public proposalCount;

    constructor(address[] memory members, uint16 quorumBasisPoints) {
        if (members.length == 0 || quorumBasisPoints == 0 || quorumBasisPoints > 10_000) {
            revert InvalidConfig();
        }
        for (uint256 i; i < members.length; ++i) {
            address account = members[i];
            if (account == address(0) || member[account]) revert InvalidConfig();
            member[account] = true;
        }
        memberCount = members.length;
        quorumCount = (members.length * quorumBasisPoints + 9_999) / 10_000;
    }

    modifier onlyMember() {
        if (!member[msg.sender]) revert NotMember();
        _;
    }

    function createProposal(uint64 deadline) external onlyMember returns (uint256 id) {
        if (deadline <= block.timestamp) revert InvalidDeadline();
        id = ++proposalCount;
        proposals[id].deadline = deadline;
        emit ProposalCreated(id, msg.sender, deadline);
    }

    function vote(uint256 id, bool support) external onlyMember {
        Proposal storage proposal = _proposal(id);
        if (block.timestamp >= proposal.deadline) revert VotingClosed();
        if (voted[id][msg.sender]) revert DuplicateVote();
        voted[id][msg.sender] = true;
        if (support) ++proposal.yes;
        else ++proposal.no;
        emit VoteCast(id, msg.sender, support);
    }

    function finalize(uint256 id) external {
        Proposal storage proposal = _proposal(id);
        if (block.timestamp < proposal.deadline) revert VotingOpen();
        if (proposal.finalized) revert AlreadyFinalized();
        proposal.finalized = true;
        (,, bool quorum, bool passed,) = result(id);
        emit Finalized(id, proposal.yes, proposal.no, quorum, passed);
    }

    function result(uint256 id)
        public view returns (uint256 yes, uint256 no, bool quorum, bool passed, bool finalized)
    {
        Proposal storage proposal = _proposal(id);
        yes = proposal.yes;
        no = proposal.no;
        quorum = yes + no >= quorumCount;
        finalized = proposal.finalized;
        passed = finalized && quorum && yes > no;
    }

    function _proposal(uint256 id) private view returns (Proposal storage proposal) {
        if (id == 0 || id > proposalCount) revert UnknownProposal();
        return proposals[id];
    }
}
